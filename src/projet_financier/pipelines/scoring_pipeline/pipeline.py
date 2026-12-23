from kedro.pipeline import Pipeline, node
from .nodes import run_scoring_check

def create_pipeline(**kwargs) -> Pipeline:
    return Pipeline(
        [
            node(
                func=run_scoring_check,
                inputs="params:scoring_input",
                outputs="scoring_check_output",
                name="run_scoring_check_node",
            )
        ]
    )
