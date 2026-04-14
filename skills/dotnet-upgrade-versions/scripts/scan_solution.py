#!/usr/bin/env python3
"""
scan_solution.py — Automata Fase 0 (Diagnóstico)

Ejecuta exploración completa de compatibilidad .NET 10 sin modificar archivos.
Genera reporte en Markdown con riesgos categorizados y plan sugerido de fases.

Uso:
    python scripts/scan_solution.py <ruta-solucion> [--output diagnostic_report.md]
"""

import sys
import os
import re
import json
import subprocess
from pathlib import Path
from dataclasses import dataclass
from typing import List, Dict, Tuple, Optional


@dataclass
class ProjectInfo:
    """Información de un proyecto .csproj"""
    path: str
    name: str
    target_framework: str
    has_newtonsoft: bool = False
    has_mediatr: bool = False
    has_automapper: bool = False
    outdated_packages: List[str] = None
    vulnerable_packages: List[str] = None

    def __post_init__(self):
        if self.outdated_packages is None:
            self.outdated_packages = []
        if self.vulnerable_packages is None:
            self.vulnerable_packages = []


@dataclass
class SolutionDiagnostic:
    """Resultado completo del diagnóstico"""
    projects: List[ProjectInfo]
    dockerfiles: List[Tuple[str, List[str]]]  # (path, image_versions)
    global_json_sdk: Optional[str]
    has_directory_build_props: bool
    has_directory_packages_props: bool
    tests_exist: bool
    tests_passing: bool
    blockers: List[str]


class SolutionScanner:
    def __init__(self, solution_root: str):
        self.root = Path(solution_root)
        if not self.root.exists():
            raise FileNotFoundError(f"No se encontró la ruta: {solution_root}")

    def scan(self) -> SolutionDiagnostic:
        """Ejecuta escaneo completo"""
        print("[*] Explorando estructura de solución...")

        projects = self._scan_projects()
        dockerfiles = self._scan_dockerfiles()
        global_json_sdk = self._scan_global_json()
        dir_build_props = (self.root / "Directory.Build.props").exists()
        dir_packages_props = (self.root / "Directory.Packages.props").exists()

        print(f"[*] Encontrados {len(projects)} proyectos")
        print("[*] Ejecutando dotnet list package...")
        self._enrich_packages(projects)

        print("[*] Ejecutando dotnet test...")
        tests_exist, tests_passing = self._run_tests()

        blockers = self._identify_blockers(projects)

        return SolutionDiagnostic(
            projects=projects,
            dockerfiles=dockerfiles,
            global_json_sdk=global_json_sdk,
            has_directory_build_props=dir_build_props,
            has_directory_packages_props=dir_packages_props,
            tests_exist=tests_exist,
            tests_passing=tests_passing,
            blockers=blockers
        )

    def _scan_projects(self) -> List[ProjectInfo]:
        """Encuentra todos los .csproj y extrae TargetFramework"""
        projects = []
        for csproj in self.root.rglob("*.csproj"):
            # Ignorar directorios de herramientas/tests especiales
            if "bin" in csproj.parts or "obj" in csproj.parts:
                continue

            try:
                content = csproj.read_text(encoding="utf-8")

                # Extraer TargetFramework (prioridad: TargetFrameworks → TargetFramework)
                tf_multi = re.search(r"<TargetFrameworks?[^>]*>([^<]+)</TargetFrameworks?>", content)
                target_fw = tf_multi.group(1).split(";")[0] if tf_multi else "unknown"

                # Detectar dependencias
                has_newtonsoft = "Newtonsoft.Json" in content
                has_mediatr = "MediatR" in content and "MediatR.Extensions" not in content
                has_automapper = "AutoMapper" in content

                projects.append(ProjectInfo(
                    path=str(csproj),
                    name=csproj.stem,
                    target_framework=target_fw,
                    has_newtonsoft=has_newtonsoft,
                    has_mediatr=has_mediatr,
                    has_automapper=has_automapper
                ))
            except Exception as e:
                print(f"[!] Error leyendo {csproj}: {e}")

        return projects

    def _scan_dockerfiles(self) -> List[Tuple[str, List[str]]]:
        """Encuentra Dockerfiles y extrae versiones de imagen"""
        dockerfiles = []
        for dockerfile in self.root.rglob("Dockerfile*"):
            try:
                content = dockerfile.read_text(encoding="utf-8")
                images = re.findall(
                    r"FROM\s+(mcr\.microsoft\.com/dotnet/[^\s:]+):([^\s]+)",
                    content
                )
                if images:
                    dockerfiles.append((str(dockerfile), images))
            except Exception as e:
                print(f"[!] Error leyendo {dockerfile}: {e}")

        return dockerfiles

    def _scan_global_json(self) -> Optional[str]:
        """Lee global.json y extrae versión de SDK"""
        global_json = self.root / "global.json"
        if global_json.exists():
            try:
                data = json.loads(global_json.read_text())
                return data.get("sdk", {}).get("version")
            except Exception as e:
                print(f"[!] Error leyendo global.json: {e}")
        return None

    def _enrich_packages(self, projects: List[ProjectInfo]) -> None:
        """Ejecuta dotnet list package por proyecto"""
        for proj in projects:
            try:
                # Outdated
                result = subprocess.run(
                    ["dotnet", "list", proj["path"], "package", "--outdated"],
                    capture_output=True,
                    text=True,
                    timeout=30,
                    cwd=str(self.root)
                )
                if result.returncode == 0:
                    # Parse simple: líneas con versiones
                    for line in result.stdout.split("\n"):
                        if " > " in line:  # Formato: Package > [Current] > [Latest]
                            parts = line.split()
                            if parts:
                                proj.outdated_packages.append(parts[0])
            except Exception as e:
                print(f"[!] Error ejecutando dotnet list package en {proj.name}: {e}")

    def _run_tests(self) -> Tuple[bool, bool]:
        """Ejecuta dotnet test y devuelve (exists, passing)"""
        try:
            result = subprocess.run(
                ["dotnet", "test", "--verbosity", "quiet"],
                capture_output=True,
                text=True,
                timeout=120,
                cwd=str(self.root)
            )
            tests_exist = result.returncode != 1  # 1 = no tests found
            tests_passing = result.returncode == 0
            return tests_exist, tests_passing
        except subprocess.TimeoutExpired:
            print("[!] dotnet test excedió timeout")
            return True, False
        except Exception as e:
            print(f"[!] Error ejecutando dotnet test: {e}")
            return False, False

    def _identify_blockers(self, projects: List[ProjectInfo]) -> List[str]:
        """Identifica paquetes o patrones que pueden bloquear la migración"""
        blockers = []

        # Chequear paquetes sin soporte declarado para .NET 10
        # (Esto es heurístico; en producción deberías consultar NuGet.org)
        problematic_patterns = {
            "EntityFramework": "EntityFramework (v5) no soporta .NET 10. Usar EF Core.",
            "log4net": "log4net podría tener issues. Considerar migración a Serilog.",
        }

        for proj in projects:
            content = Path(proj.path).read_text(encoding="utf-8")
            for pattern, msg in problematic_patterns.items():
                if pattern in content:
                    blockers.append(f"{proj.name}: {msg}")

        return blockers


def generate_markdown_report(diagnostic: SolutionDiagnostic) -> str:
    """Genera reporte en Markdown"""
    lines = [
        "# Diagnóstico de Compatibilidad .NET 10",
        "",
        "## Plataforma",
        ""
    ]

    # Tabla de proyectos
    lines.append("| Proyecto | TFM | Newtonsoft | MediatR | AutoMapper |")
    lines.append("|----------|-----|-----------|---------|-----------|")
    for proj in diagnostic.projects:
        lines.append(
            f"| {proj.name} | {proj.target_framework} | "
            f"{'✓' if proj.has_newtonsoft else '—'} | "
            f"{'✓' if proj.has_mediatr else '—'} | "
            f"{'✓' if proj.has_automapper else '—'} |"
        )

    lines.extend(["", "## Docker", ""])
    if diagnostic.dockerfiles:
        lines.append("| Dockerfile | Imagen | Versión |")
        lines.append("|-----------|--------|---------|")
        for path, images in diagnostic.dockerfiles:
            for img_name, version in images:
                lines.append(f"| {Path(path).name} | {img_name} | {version} |")
    else:
        lines.append("No se encontraron Dockerfiles.")

    lines.extend(["", "## NuGet Outdated", ""])
    any_outdated = any(p.outdated_packages for p in diagnostic.projects)
    if any_outdated:
        for proj in diagnostic.projects:
            if proj.outdated_packages:
                lines.append(f"**{proj.name}**: {', '.join(proj.outdated_packages[:5])}")
    else:
        lines.append("Todos los paquetes están actualizados.")

    lines.extend(["", "## Tests", ""])
    lines.append(f"- Existen: {'Sí' if diagnostic.tests_exist else 'No'}")
    lines.append(f"- Pasan: {'Sí' if diagnostic.tests_passing else 'No'}")

    if diagnostic.blockers:
        lines.extend(["", "## ⚠️ Bloqueantes Identificados", ""])
        for blocker in diagnostic.blockers:
            lines.append(f"- {blocker}")

    lines.extend(["", "## Secuencia Sugerida", ""])
    lines.extend([
        "- **Fase 0**: ✓ Diagnóstico completado",
        "- **Fase 1**: Upgrade TFM a net10.0 + Dockerfiles",
        "- **Fase 2**: Actualizar NuGet",
    ])

    if any(p.has_newtonsoft for p in diagnostic.projects):
        lines.append("- **Fase 3**: Migrar Newtonsoft.Json → System.Text.Json")
    if any(p.has_mediatr for p in diagnostic.projects):
        lines.append("- **Fase 4**: MediatR → WolverineFx")
    if any(p.has_automapper for p in diagnostic.projects):
        lines.append("- **Fase 5**: AutoMapper → LINQ projections")

    return "\n".join(lines)


def main():
    if len(sys.argv) < 2:
        print(f"Uso: {sys.argv[0]} <ruta-solucion> [--output archivo.md]")
        sys.exit(1)

    solution_root = sys.argv[1]
    output_file = None

    if "--output" in sys.argv:
        idx = sys.argv.index("--output")
        if idx + 1 < len(sys.argv):
            output_file = sys.argv[idx + 1]

    scanner = SolutionScanner(solution_root)
    diagnostic = scanner.scan()

    report = generate_markdown_report(diagnostic)

    if output_file:
        Path(output_file).write_text(report)
        print(f"\n[✓] Reporte guardado en: {output_file}")
    else:
        print("\n" + report)


if __name__ == "__main__":
    main()
