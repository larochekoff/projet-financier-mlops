from kedro.pipeline import Pipeline
from .pipelines.scoring_pipeline import create_pipeline as create_scoring_pipeline

def register_pipelines() -> dict[str, Pipeline]:
    scoring_pipeline = create_scoring_pipeline()
    return {
        "scoring_pipeline": scoring_pipeline,
        "__default__": scoring_pipeline,
    }
