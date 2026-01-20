#!/usr/bin/env python3
"""
Architecture YAML to JSON Converter with Validation

Scans sample YAML files, validates them against the JSON Schema,
and converts valid files to JSON format.

Usage:
    python convert_and_validate.py
    python convert_and_validate.py --output-dir ../output
    python convert_and_validate.py --samples-dir ../samples --output-dir ../json
"""

import sys
import json
import yaml
from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional
import argparse
from datetime import datetime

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
    CYAN = '\033[96m'
    RESET = '\033[0m'
    BOLD = '\033[1m'


class ArchitectureConverter:
    """Handles conversion and validation of architecture files"""

    def __init__(self, schema_path: Path, samples_dir: Path, output_dir: Path):
        self.schema_path = schema_path
        self.samples_dir = samples_dir
        self.output_dir = output_dir
        self.schema = None
        self.stats = {
            'total': 0,
            'validated': 0,
            'failed': 0,
            'converted': 0,
            'skipped': 0
        }

    def load_schema(self) -> bool:
        """Load JSON Schema from file"""
        try:
            with open(self.schema_path, 'r') as f:
                self.schema = json.load(f)
            print(f"{Colors.GREEN}✅ Schema loaded: {self.schema_path.name}{Colors.RESET}")
            return True
        except FileNotFoundError:
            print(f"{Colors.RED}❌ Schema file not found: {self.schema_path}{Colors.RESET}")
            return False
        except json.JSONDecodeError as e:
            print(f"{Colors.RED}❌ Invalid JSON in schema: {e}{Colors.RESET}")
            return False

    def load_yaml(self, yaml_path: Path) -> Optional[Dict[str, Any]]:
        """Load architecture YAML file"""
        try:
            with open(yaml_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        except FileNotFoundError:
            print(f"{Colors.RED}❌ File not found: {yaml_path}{Colors.RESET}")
            return None
        except yaml.YAMLError as e:
            print(f"{Colors.RED}❌ Invalid YAML: {e}{Colors.RESET}")
            return None

    def validate_architecture(self, architecture: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """
        Validate architecture against schema

        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []

        try:
            validate(instance=architecture, schema=self.schema)
            return True, []
        except ValidationError as e:
            errors.append(f"Validation Error: {e.message}")
            if e.path:
                errors.append(f"Path: {' -> '.join(str(p) for p in e.path)}")
            if e.context:
                for context_error in e.context:
                    errors.append(f"  - {context_error.message}")
            return False, errors
        except SchemaError as e:
            errors.append(f"Schema Error: {e.message}")
            return False, errors

    def write_json(self, data: Dict[str, Any], output_path: Path) -> bool:
        """Write data to JSON file with pretty formatting"""
        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False, sort_keys=False)
            return True
        except Exception as e:
            print(f"{Colors.RED}❌ Failed to write JSON: {e}{Colors.RESET}")
            return False

    def get_architecture_summary(self, architecture: Dict[str, Any]) -> Dict[str, Any]:
        """Extract summary information from architecture"""
        arch = architecture.get('architecture', {})
        meta = architecture.get('metadata', {})

        return {
            'name': arch.get('name', 'Unknown'),
            'version': arch.get('version', 'Unknown'),
            'type': arch.get('type', 'Unknown'),
            'component_count': len(arch.get('components', [])),
            'communication_count': len(arch.get('communication', [])),
            'owner': meta.get('owner', 'Unknown'),
            'tags': meta.get('tags', []),
            'compliance': meta.get('compliance', [])
        }

    def process_file(self, yaml_path: Path, verbose: bool = False) -> bool:
        """
        Process a single YAML file: validate and convert to JSON

        Returns:
            True if successful, False otherwise
        """
        print(f"\n{Colors.CYAN}{'─' * 70}{Colors.RESET}")
        print(f"{Colors.BOLD}Processing: {yaml_path.name}{Colors.RESET}")
        print(f"{Colors.CYAN}{'─' * 70}{Colors.RESET}")

        # Load YAML
        print(f"📄 Loading YAML file...")
        architecture = self.load_yaml(yaml_path)
        if architecture is None:
            self.stats['failed'] += 1
            return False

        # Get summary for logging
        summary = self.get_architecture_summary(architecture)
        if verbose:
            print(f"  Name: {Colors.BLUE}{summary['name']}{Colors.RESET}")
            print(f"  Type: {summary['type']}")
            print(f"  Components: {summary['component_count']}")

        # Validate
        print(f"🔍 Validating against schema...")
        is_valid, errors = self.validate_architecture(architecture)

        if not is_valid:
            print(f"{Colors.RED}❌ Validation FAILED{Colors.RESET}")
            print(f"\n{Colors.BOLD}Errors:{Colors.RESET}")
            for error in errors:
                print(f"  {error}")
            self.stats['failed'] += 1
            return False

        print(f"{Colors.GREEN}✅ Validation PASSED{Colors.RESET}")
        self.stats['validated'] += 1

        # Prepare output path
        output_filename = yaml_path.stem + '.json'
        output_path = self.output_dir / output_filename

        # Check if output file already exists
        if output_path.exists():
            print(f"⚠️  Output file already exists: {output_path.name}")
            # Could add --force flag to overwrite, for now we overwrite

        # Convert to JSON
        print(f"💾 Converting to JSON...")
        if self.write_json(architecture, output_path):
            file_size = output_path.stat().st_size
            print(f"{Colors.GREEN}✅ JSON written: {output_path.name} ({file_size:,} bytes){Colors.RESET}")
            self.stats['converted'] += 1
            return True
        else:
            self.stats['failed'] += 1
            return False

    def process_all(self, verbose: bool = False, dry_run: bool = False) -> None:
        """Process all YAML files in samples directory"""
        # Ensure output directory exists
        if not dry_run:
            self.output_dir.mkdir(parents=True, exist_ok=True)
            print(f"📁 Output directory: {self.output_dir}")

        # Find all YAML files
        yaml_files = list(self.samples_dir.glob('*.yaml')) + list(self.samples_dir.glob('*.yml'))
        yaml_files = sorted(yaml_files)

        if not yaml_files:
            print(f"{Colors.YELLOW}⚠️  No YAML files found in {self.samples_dir}{Colors.RESET}")
            return

        self.stats['total'] = len(yaml_files)
        print(f"\n{Colors.BOLD}Found {len(yaml_files)} YAML file(s) to process{Colors.RESET}\n")

        if dry_run:
            print(f"{Colors.YELLOW}🔍 DRY RUN MODE - No files will be written{Colors.RESET}\n")

        # Process each file
        for yaml_file in yaml_files:
            if dry_run:
                # Only validate in dry run mode
                architecture = self.load_yaml(yaml_file)
                if architecture:
                    is_valid, errors = self.validate_architecture(architecture)
                    status = f"{Colors.GREEN}✅ VALID{Colors.RESET}" if is_valid else f"{Colors.RED}❌ INVALID{Colors.RESET}"
                    print(f"{yaml_file.name}: {status}")
                    if is_valid:
                        self.stats['validated'] += 1
                    else:
                        self.stats['failed'] += 1
                        if verbose and errors:
                            for error in errors:
                                print(f"  {error}")
            else:
                self.process_file(yaml_file, verbose)

    def print_summary(self) -> None:
        """Print processing summary"""
        print(f"\n{Colors.BOLD}{'═' * 70}{Colors.RESET}")
        print(f"{Colors.BOLD}Processing Summary{Colors.RESET}")
        print(f"{Colors.BOLD}{'═' * 70}{Colors.RESET}")

        print(f"Total files:      {self.stats['total']}")
        print(f"{Colors.GREEN}✅ Validated:     {self.stats['validated']}{Colors.RESET}")
        print(f"{Colors.GREEN}💾 Converted:     {self.stats['converted']}{Colors.RESET}")
        print(f"{Colors.RED}❌ Failed:        {self.stats['failed']}{Colors.RESET}")

        if self.stats['converted'] > 0:
            print(f"\n{Colors.BLUE}📂 JSON files saved to: {self.output_dir}{Colors.RESET}")

        success_rate = (self.stats['validated'] / self.stats['total'] * 100) if self.stats['total'] > 0 else 0
        print(f"\nSuccess rate: {success_rate:.1f}%")

    def generate_index(self) -> None:
        """Generate an index.json file with all architectures"""
        json_files = list(self.output_dir.glob('*.json'))

        if not json_files:
            return

        print(f"\n{Colors.CYAN}📋 Generating index file...{Colors.RESET}")

        index = {
            'generated_at': datetime.utcnow().isoformat() + 'Z',
            'total_architectures': len(json_files),
            'architectures': []
        }

        for json_file in sorted(json_files):
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    summary = self.get_architecture_summary(data)
                    summary['file'] = json_file.name
                    index['architectures'].append(summary)
            except Exception as e:
                print(f"{Colors.YELLOW}⚠️  Could not read {json_file.name}: {e}{Colors.RESET}")

        index_path = self.output_dir / 'index.json'
        if self.write_json(index, index_path):
            print(f"{Colors.GREEN}✅ Index created: {index_path.name}{Colors.RESET}")


def main():
    parser = argparse.ArgumentParser(
        description='Convert and validate architecture YAML files to JSON',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Process all samples with default settings
  python convert_and_validate.py

  # Specify custom directories
  python convert_and_validate.py --samples-dir ../samples --output-dir ../json

  # Verbose mode with detailed output
  python convert_and_validate.py --verbose

  # Dry run (validation only, no file writes)
  python convert_and_validate.py --dry-run

  # Generate index file
  python convert_and_validate.py --generate-index
        """
    )

    parser.add_argument(
        '--samples-dir',
        type=Path,
        default=Path(__file__).parent.parent / 'samples',
        help='Directory containing YAML sample files (default: ../samples)'
    )

    parser.add_argument(
        '--output-dir',
        type=Path,
        default=Path(__file__).parent.parent / 'samples' / 'json',
        help='Directory to write JSON files (default: ../samples/json)'
    )

    parser.add_argument(
        '--schema',
        type=Path,
        default=Path(__file__).parent / 'architecture-schema.json',
        help='Path to JSON Schema file (default: ./architecture-schema.json)'
    )

    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Show detailed output including architecture summaries'
    )

    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Validate only, do not write any files'
    )

    parser.add_argument(
        '--generate-index',
        action='store_true',
        help='Generate an index.json file listing all architectures'
    )

    args = parser.parse_args()

    # Print header
    print(f"\n{Colors.BOLD}{'═' * 70}{Colors.RESET}")
    print(f"{Colors.BOLD}Architecture YAML to JSON Converter{Colors.RESET}")
    print(f"{Colors.BOLD}{'═' * 70}{Colors.RESET}\n")

    # Initialize converter
    converter = ArchitectureConverter(
        schema_path=args.schema,
        samples_dir=args.samples_dir,
        output_dir=args.output_dir
    )

    # Load schema
    if not converter.load_schema():
        sys.exit(1)

    print(f"📂 Samples directory: {args.samples_dir}")

    # Process files
    converter.process_all(verbose=args.verbose, dry_run=args.dry_run)

    # Generate index if requested
    if args.generate_index and not args.dry_run:
        converter.generate_index()

    # Print summary
    converter.print_summary()

    # Exit with appropriate code
    sys.exit(0 if converter.stats['failed'] == 0 else 1)


if __name__ == '__main__':
    main()
