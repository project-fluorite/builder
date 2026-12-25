import argparse


class ArgumentParser:
    def __init__(self):
        self.parser = argparse.ArgumentParser(
            description="FluoriteOS system builder",
            formatter_class=argparse.RawDescriptionHelpFormatter
        )
        
        subparsers = self.parser.add_subparsers(dest="command", required=True)
        
        # Build command
        build_parser = subparsers.add_parser("build", help="Build recipe")
        build_parser.add_argument("recipe", help="Which recipe to build")
        build_parser.add_argument("--from-step", "-s", type=int, default=1,
                                help="Start from specific step")
        build_parser.add_argument("--params", "-p", type=str, default="",
                                help="Custom JSON parameters for recipe")
        
        # Clean command
        clean_parser = subparsers.add_parser("clean", help="Clean artifacts")
        clean_parser.add_argument("target", nargs="?", help="Target to clean")
        clean_parser.add_argument("--all", action="store_true", help="Clean everything")
        clean_parser.add_argument("--cache", action="store_true", help="Clean only cache")
        clean_parser.add_argument("--logs", action="store_true", help="Clean logs")

    def parse(self):
        return self.parser.parse_args()