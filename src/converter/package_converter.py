"""Convert Oracle packages to PySpark modules or Databricks SQL schemas."""

from __future__ import annotations

from dataclasses import dataclass, field

from src.parser.ast_nodes import PackageSpecNode, PackageBodyNode
from src.utils.config import OutputFormat


@dataclass
class PackageConversion:
    name: str = ""
    code: str = ""
    confidence: float = 1.0
    warnings: list[str] = field(default_factory=list)
    output_files: dict[str, str] = field(default_factory=dict)


def convert_package_pyspark(spec: PackageSpecNode | None, body: PackageBodyNode | None) -> PackageConversion:
    """Convert Oracle package → Python module.

    The body's procedures and functions become top-level defs in the module.
    Package-level variables become module-level variables.
    """
    name = (body or spec).name if (body or spec) else "unknown"
    warnings: list[str] = []

    header = f'"""\nConverted from Oracle package: {name}\n"""\n\n'
    code_parts: list[str] = [header]

    if spec:
        for decl in spec.declarations:
            code_parts.append(f"# Package spec declaration: {type(decl).__name__}")

    if body:
        if body.declarations:
            code_parts.append("# Package-level variables")
            for decl in body.declarations:
                code_parts.append(f"# {type(decl).__name__}: (see converted declarations)")

        for proc in body.procedures:
            code_parts.append(f"\ndef {proc.name}(spark):")
            code_parts.append(f'    """Converted from package {name}.{proc.name}"""')
            code_parts.append("    pass  # Body will be filled by orchestrator\n")

        for func in body.functions:
            code_parts.append(f"\ndef {func.name}(spark):")
            code_parts.append(f'    """Converted from package {name}.{func.name}"""')
            code_parts.append("    pass  # Body will be filled by orchestrator\n")

        if body.init_block:
            warnings.append("Package initialisation block requires manual review")

    return PackageConversion(
        name=name,
        code="\n".join(code_parts),
        confidence=0.7,
        warnings=warnings,
    )


def convert_package_sql(spec: PackageSpecNode | None, body: PackageBodyNode | None) -> PackageConversion:
    """Convert Oracle package → Databricks SQL schema + individual procedures."""
    name = (body or spec).name if (body or spec) else "unknown"
    warnings: list[str] = []
    parts: list[str] = []

    parts.append(f"-- Converted from Oracle package: {name}")
    parts.append(f"CREATE SCHEMA IF NOT EXISTS {name};\n")

    if body:
        for proc in body.procedures:
            parts.append(f"CREATE OR REPLACE PROCEDURE {name}.{proc.name}()")
            parts.append("LANGUAGE SQL")
            parts.append("BEGIN")
            parts.append("  -- Body will be filled by orchestrator")
            parts.append("END;\n")

        for func in body.functions:
            parts.append(f"CREATE OR REPLACE FUNCTION {name}.{func.name}()")
            parts.append(f"RETURNS STRING")
            parts.append("LANGUAGE SQL")
            parts.append("RETURN NULL;\n")

        if body.init_block:
            warnings.append("Package initialisation block requires manual review")

    return PackageConversion(
        name=name,
        code="\n".join(parts),
        confidence=0.6,
        warnings=warnings,
    )
