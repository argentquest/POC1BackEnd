#!/usr/bin/env python3
"""
Architecture Definition Validator

Validates architecture YAML files against the JSON Schema definition.

Usage:
    python validate_architecture.py <yaml_file>
    python validate_architecture.py --all
"""

import sys
import json
import yaml
from pathlib import Path
from typing import Dict, Any, List, Tuple
import argparse

try:
    import jsonschema
    from jsonschema import validate, ValidationError, SchemaError
except ImportError:
    print("❌ Error: jsonschema package not found")
    print("Install it with: pip install jsonschema")
    sys.exit(1)


class Colors:
    """ANSI color codes"""
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    RESET = '\033[0m'
    BOLD = '\033[1m'


def load_schema(schema_path: Path) -> Dict[str, Any]:
    """Load JSON Schema from file"""
    try:
        with open(schema_path, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"{Colors.RED}❌ Schema file not found: {schema_path}{Colors.RESET}")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"{Colors.RED}❌ Invalid JSON in schema: {e}{Colors.RESET}")
        sys.exit(1)


def load_architecture(yaml_path: Path) -> Dict[str, Any]:
    """Load architecture YAML file"""
    try:
        with open(yaml_path, 'r') as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        print(f"{Colors.RED}❌ File not found: {yaml_path}{Colors.RESET}")
        sys.exit(1)
    except yaml.YAMLError as e:
        print(f"{Colors.RED}❌ Invalid YAML: {e}{Colors.RESET}")
        sys.exit(1)


def validate_architecture(architecture: Dict[str, Any], schema: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """
    Validate architecture against schema

    Returns:
        Tuple of (is_valid, list_of_errors)
    """
    errors = []

    try:
        validate(instance=architecture, schema=schema)
        return True, []
    except ValidationError as e:
        errors.append(f"Validation Error: {e.message}")
        errors.append(f"Path: {' -> '.join(str(p) for p in e.path)}")
        if e.context:
            for context_error in e.context:
                errors.append(f"  - {context_error.message}")
        return False, errors
    except SchemaError as e:
        errors.append(f"Schema Error: {e.message}")
        return False, errors


def print_summary(architecture: Dict[str, Any]):
    """Print architecture summary"""
    arch = architecture.get('architecture', {})
    meta = architecture.get('metadata', {})

    print(f"\n{Colors.BOLD}Architecture Summary:{Colors.RESET}")
    print(f"  Name: {Colors.BLUE}{arch.get('name', 'N/A')}{Colors.RESET}")
    print(f"  Version: {arch.get('version', 'N/A')}")
    print(f"  Type: {arch.get('type', 'N/A')}")
    print(f"  Components: {len(arch.get('components', []))}")
    print(f"  Communications: {len(arch.get('communication', []))}")
    print(f"  Owner: {meta.get('owner', 'N/A')}")

    compliance = meta.get('compliance', [])
    if compliance:
        print(f"  Compliance: {', '.join(compliance)}")

    tags = meta.get('tags', [])
    if tags:
        print(f"  Tags: {', '.join(tags[:5])}")


def validate_file(yaml_path: Path, schema: Dict[str, Any], verbose: bool = False) -> bool:
    """Validate a single architecture file"""
    print(f"\n{Colors.BOLD}Validating: {yaml_path.name}{Colors.RESET}")
    print("-" * 60)

    # Load architecture
    architecture = load_architecture(yaml_path)

    # Validate
    is_valid, errors = validate_architecture(architecture, schema)

    if is_valid:
        print(f"{Colors.GREEN}✅ Valid architecture definition{Colors.RESET}")
        if verbose:
            print_summary(architecture)
        return True
    else:
        print(f"{Colors.RED}❌ Validation failed{Colors.RESET}")
        print(f"\n{Colors.BOLD}Errors:{Colors.RESET}")
        for error in errors:
            print(f"  {error}")
        if verbose:
            print_summary(architecture)
        return False


def validate_all_samples(schema: Dict[str, Any], verbose: bool = False) -> Tuple[int, int]:
    """Validate all sample YAML files"""
    samples_dir = Path(__file__).parent.parent / 'samples'
    yaml_files = list(samples_dir.glob('*.yaml'))

    if not yaml_files:
        print(f"{Colors.YELLOW}⚠️  No YAML files found in {samples_dir}{Colors.RESET}")
        return 0, 0

    print(f"{Colors.BOLD}Found {len(yaml_files)} architecture files{Colors.RESET}")

    passed = 0
    failed = 0

    for yaml_file in sorted(yaml_files):
        if validate_file(yaml_file, schema, verbose):
            passed += 1
        else:
            failed += 1

    return passed, failed


def main():
    parser = argparse.ArgumentParser(
        description='Validate architecture YAML files against JSON Schema',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python validate_architecture.py ../samples/ecommerce-order-service.yaml
  python validate_architecture.py --all
  python validate_architecture.py --all --verbose
        """
    )

    parser.add_argument(
        'file',
        nargs='?',
        help='Path to architecture YAML file'
    )
    parser.add_argument(
        '--all',
        action='store_true',
        help='Validate all files in samples directory'
    )
    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Show detailed output including architecture summary'
    )

    args = parser.parse_args()

    # Determine schema path
    schema_path = Path(__file__).parent / 'architecture-schema.json'

    print(f"{Colors.BOLD}{'=' * 60}{Colors.RESET}")
    print(f"{Colors.BOLD}Architecture Definition Validator{Colors.RESET}")
    print(f"{Colors.BOLD}{'=' * 60}{Colors.RESET}")
    print(f"Schema: {schema_path}")

    # Load schema
    schema = load_schema(schema_path)
    print(f"{Colors.GREEN}✅ Schema loaded successfully{Colors.RESET}")

    # Validate
    if args.all:
        passed, failed = validate_all_samples(schema, args.verbose)

        print(f"\n{Colors.BOLD}{'=' * 60}{Colors.RESET}")
        print(f"{Colors.BOLD}Validation Summary{Colors.RESET}")
        print(f"{Colors.BOLD}{'=' * 60}{Colors.RESET}")
        print(f"{Colors.GREEN}✅ Passed: {passed}{Colors.RESET}")
        print(f"{Colors.RED}❌ Failed: {failed}{Colors.RESET}")
        print(f"Total: {passed + failed}")

        sys.exit(0 if failed == 0 else 1)

    elif args.file:
        yaml_path = Path(args.file)
        success = validate_file(yaml_path, schema, args.verbose)

        print(f"\n{Colors.BOLD}{'=' * 60}{Colors.RESET}")
        sys.exit(0 if success else 1)

    else:
        parser.print_help()
        sys.exit(1)


if __name__ == '__main__':
    main()
