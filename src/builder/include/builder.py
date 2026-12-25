from builder.include.recipes import recipes
import json


class Builder:
    def __init__(self):
        ...

    def fail(self, text: str):
        print(f"Build failed: {text}")

    def build(self, recipe_name: str, cust_params: dict, sstep: int = 1):

        # Checking recipe
        
        if not recipe_name in recipes:
            print(f"\033[31mUnknown recipe: {recipe_name}\033[0m")
            return 1
        
        recipe = recipes[recipe_name]

        for i in ["steps", "params"]:
            if not hasattr(recipe, i):
                print(f"\033[31mRecipe {recipe_name} missing \"{i}\" \033[0m")
                return 1
            
        # Recipe is ok, starting build

        params = recipe.params
        params.update(cust_params)
        
        print(f"Build parameters: \n{json.dumps(params, indent=4)}")

        print(f"\033[36mStarting building recipe {recipe_name}\033[0m")

        if sstep > 1:
            print(f"Starting from step {sstep}/{len(recipe.steps)}")
        if sstep < 1:
            print("Why did you passed step less than 1?")
            print(f"Anyway starting with step 1/{len(recipe.steps)}")

        for n, step in enumerate(recipe.steps):

            if n + 1 >= sstep:

                name = step.__name__.replace("_", " ")
                print(f"Running step {n+1}/{len(recipe.steps)} ({name})...")

                try:
                    r = step(params)
                except Exception as e:
                    print(f"\n\033[31mBuild failed: {str(e)}\033[0m")
                    return 1
        
        print("\033[32mBuilding done!\033[0m")
