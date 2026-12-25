from builder.include import builder
from builder.include import argparser
import json


class Main:
    def __init__(self):
        
        argp = argparser.ArgumentParser()
        args = argp.parse()

        params = json.loads(args.params) if args.params else {}
        
        self.builder = builder.Builder()
        self.builder.build(args.recipe, params, args.from_step)


if __name__ == "__main__":
    Main()
