"""
Architecture to Markdown Converter

Converts architecture JSON content to human-readable markdown format.
"""

from datetime import datetime
from typing import Any
import json


def format_type(type_str: str | None) -> str:
    """Format a type string for display (e.g., 'rest-api' -> 'REST API')."""
    if not type_str:
        return "Unknown"
    return " ".join(word.upper() for word in type_str.split("-"))


def format_strategy(strategy: str | None) -> str:
    """Format a strategy string for display (e.g., 'rolling-update' -> 'Rolling Update')."""
    if not strategy:
        return "Unknown"
    return " ".join(word.capitalize() for word in strategy.split("-"))


def format_date(date_string: str | None) -> str:
    """Format an ISO date string for display."""
    if not date_string:
        return "N/A"
    try:
        dt = datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        return dt.strftime("%B %d, %Y at %I:%M %p")
    except Exception:
        return date_string


def format_resources(resources: dict[str, Any] | None) -> str:
    """Generate resources string."""
    if not resources:
        return ""

    parts = []
    if resources.get("cpu"):
        parts.append(f"CPU: {resources['cpu']}")
    if resources.get("memory"):
        parts.append(f"Memory: {resources['memory']}")
    if resources.get("storage"):
        parts.append(f"Storage: {resources['storage']}")

    return ", ".join(parts) if parts else ""


def escape_table_cell(value: Any) -> str:
    """Escape content for safe table rendering."""
    if value is None:
        return "-"
    if isinstance(value, bool):
        text = "true" if value else "false"
    elif isinstance(value, (int, float)):
        text = str(value)
    elif isinstance(value, str):
        text = value
    else:
        try:
            text = json.dumps(value)
        except TypeError:
            text = str(value)
    return text.replace("|", "\\|").replace("\r\n", "\n").replace("\n", "<br />")


def format_key_label(key: str) -> str:
    """Convert a key into a human-friendly label."""
    return " ".join(word.capitalize() for word in key.replace("-", " ").replace("_", " ").split())


def build_key_value_table(obj: dict[str, Any]) -> list[str]:
    """Build a markdown key/value table for an object."""
    lines = ["| Property | Value |", "|----------|-------|"]
    for key in obj.keys():
        lines.append(f"| {format_key_label(key)} | {escape_table_cell(obj[key])} |")
    return lines


def count_resource_fields(resources: dict[str, Any]) -> int:
    return sum(
        1
        for key in ("cpu", "memory", "storage")
        if resources.get(key) not in (None, "")
    )


def build_resources_table(resources: dict[str, Any]) -> list[str]:
    return [
        "| CPU | Memory | Storage |",
        "|-----|--------|---------|",
        f"| {escape_table_cell(resources.get('cpu', '-'))} | {escape_table_cell(resources.get('memory', '-'))} | {escape_table_cell(resources.get('storage', '-'))} |",
    ]


def architecture_to_markdown(content: dict[str, Any]) -> str:
    """
    Convert architecture JSON content to markdown format.

    Args:
        content: The parsed architecture content (from YAML/JSON)

    Returns:
        Formatted markdown string
    """
    arch = content.get("architecture", {})
    metadata = content.get("metadata", {})
    lines: list[str] = []

    # Title and description
    lines.append(f"# Architecture: {arch.get('name', 'Untitled Architecture')}")
    lines.append("")

    if arch.get("description"):
        lines.append(f"> {arch['description']}")
        lines.append("")

    # Overview table
    lines.append("## Overview")
    lines.append("")
    lines.append("| Property | Value |")
    lines.append("|----------|-------|")
    lines.append(f"| **Version** | {arch.get('version', 'N/A')} |")
    lines.append(f"| **Type** | {format_strategy(arch.get('type', 'unknown'))} |")
    lines.append(f"| **Owner** | {metadata.get('owner', 'N/A')} |")
    lines.append(f"| **Created** | {format_date(metadata.get('created', ''))} |")
    lines.append(f"| **Updated** | {format_date(metadata.get('updated', ''))} |")
    if metadata.get("documentation_url"):
        lines.append(f"| **Documentation** | [Link]({metadata['documentation_url']}) |")
    if metadata.get("source_repo"):
        lines.append(f"| **Source Repo** | {escape_table_cell(metadata['source_repo'])} |")
    if metadata.get("source_pr") is not None:
        source_pr = metadata.get("source_pr")
        if metadata.get("source_repo"):
            pr_value = f"[{metadata['source_repo']}#{source_pr}](https://github.com/{metadata['source_repo']}/pull/{source_pr})"
        else:
            pr_value = f"#{source_pr}"
        lines.append(f"| **Source PR** | {pr_value} |")
    if metadata.get("source_user"):
        source_user = escape_table_cell(metadata.get("source_user"))
        lines.append(f"| **Source User** | [{source_user}](https://github.com/{source_user}) |")
    lines.append("")

    # Components section
    components = arch.get("components", [])
    lines.append("## Components")
    lines.append("")
    lines.append(f"This architecture consists of **{len(components)}** components:")
    lines.append("")

    for index, component in enumerate(components, 1):
        comp_id = component.get("id", "unknown")
        comp_name = component.get("name", "Unknown Component")
        lines.append(f"### {index}. {comp_name} (`{comp_id}`)")
        lines.append("")
        lines.append(f"- **Type:** {format_type(component.get('type', 'unknown'))}")

        tech = component.get("technology", "Unknown")
        version = component.get("version")
        tech_str = f"{tech} v{version}" if version else tech
        lines.append(f"- **Technology:** {tech_str}")

        if component.get("port"):
            lines.append(f"- **Port:** {component['port']}")

        deps = component.get("dependencies", [])
        if deps:
            dep_str = ", ".join(f"`{d}`" for d in deps)
            lines.append(f"- **Dependencies:** {dep_str}")

        resources = component.get("resources")
        if resources:
            resource_count = count_resource_fields(resources)
            if resource_count > 1:
                lines.append("")
                lines.append("**Resources:**")
                lines.append("")
                lines.extend(build_resources_table(resources))
            else:
                resource_str = format_resources(resources)
                if resource_str:
                    lines.append(f"- **Resources:** {resource_str}")

        config = component.get("configuration")
        if config:
            lines.append("")
            lines.append("**Configuration:**")
            lines.append("")
            if isinstance(config, dict) and len(config.keys()) > 1:
                lines.extend(build_key_value_table(config))
            else:
                lines.append("```json")
                lines.append(json.dumps(config, indent=2))
                lines.append("```")

        lines.append("")

    # Communication Patterns section
    communication = arch.get("communication", [])
    lines.append("## Communication Patterns")
    lines.append("")
    lines.append("| From | To | Protocol | Port | Async | Description |")
    lines.append("|------|-----|----------|------|-------|-------------|")

    for comm in communication:
        async_flag = "Yes" if comm.get("async") else "No"
        port = comm.get("port", "-")
        desc = comm.get("description", "-")
        lines.append(
            f"| `{comm.get('from', '?')}` | `{comm.get('to', '?')}` | "
            f"{comm.get('protocol', '?')} | {port} | {async_flag} | {desc} |"
        )
    lines.append("")

    # Deployment section
    deployment = arch.get("deployment", {})
    lines.append("## Deployment")
    lines.append("")
    lines.append("| Property | Value |")
    lines.append("|----------|-------|")
    lines.append(f"| **Strategy** | {format_strategy(deployment.get('strategy', 'unknown'))} |")
    lines.append(f"| **Platform** | {deployment.get('platform', 'N/A')} |")

    if deployment.get("replicas") is not None:
        lines.append(f"| **Replicas** | {deployment['replicas']} |")

    dep_resources = deployment.get("resources")
    if dep_resources:
        resource_str = format_resources(dep_resources)
        if resource_str:
            lines.append(f"| **Resources** | {resource_str} |")
    lines.append("")

    health_checks = deployment.get("health_checks")
    if health_checks:
        lines.append("**Health Checks:**")
        lines.append("")
        if isinstance(health_checks, dict) and len(health_checks.keys()) > 1:
            lines.extend(build_key_value_table(health_checks))
            lines.append("")
        else:
            if health_checks.get("liveness"):
                lines.append(f"- **Liveness:** `{health_checks['liveness']}`")
            if health_checks.get("readiness"):
                lines.append(f"- **Readiness:** `{health_checks['readiness']}`")
            lines.append("")

    # Security section
    security = arch.get("security", {})
    lines.append("## Security")
    lines.append("")
    lines.append("| Aspect | Configuration |")
    lines.append("|--------|---------------|")
    auth_value = security.get("authentication") or "N/A"
    authz_value = security.get("authorization") or "N/A"
    lines.append(f"| **Authentication** | {auth_value.upper()} |")
    lines.append(f"| **Authorization** | {authz_value.upper()} |")

    encryption = security.get("encryption") or {}
    if "in_transit" in encryption:
        in_transit_value = "Yes" if encryption.get("in_transit") else "No"
    else:
        in_transit_value = "N/A"
    if "at_rest" in encryption:
        at_rest_value = "Yes" if encryption.get("at_rest") else "No"
    else:
        at_rest_value = "N/A"
    lines.append(f"| **Encryption (Transit)** | {in_transit_value} |")
    lines.append(f"| **Encryption (At Rest)** | {at_rest_value} |")

    if security.get("secrets_management"):
        lines.append(f"| **Secrets Management** | {security['secrets_management']} |")
    lines.append("")

    # Compliance section (if present)
    compliance = metadata.get("compliance", [])
    if compliance:
        lines.append("## Compliance")
        lines.append("")
        for standard in compliance:
            lines.append(f"- {standard}")
        lines.append("")

    # Tags section
    tags = metadata.get("tags", [])
    if tags:
        lines.append("## Tags")
        lines.append("")
        lines.append(" ".join(f"`{tag}`" for tag in tags))
        lines.append("")

    # Footer
    lines.append("---")
    lines.append("")
    lines.append("*Generated from ArchSync Manager*")

    return "\n".join(lines)
