import sys, json
from pathlib import Path
from typing import List
from pydantic import BaseModel, Field

sys.stdout.reconfigure(encoding="utf-8")
from studygraph.llm_clients import VisionClient
from studygraph import subjects
from studygraph.config import OUTPUTS_DIR, settings


class FigureDescription(BaseModel):
    is_informative: bool          # False for logos/decorative art
    figure_type: str              # plot|diagram|screenshot|code_output|table_image|other
    summary: str                  # 1-2 sentences, what the figure shows
    details: str                  # axes, elements, what it depicts
    visible_text: List[str] = Field(default_factory=list)      # transcribed labels
    concepts_hinted: List[str] = Field(default_factory=list)   # candidate concept names


PROMPT = (
    "You are analyzing ONE figure extracted from a {subject} textbook. "
    "Describe ONLY what is visibly present. Never infer facts not shown in the image. "
    "If it is decorative (logo, icon, cover art), set is_informative=false and keep "
    "other fields brief. figure_type must be one of: plot, diagram, screenshot, "
    "code_output, table_image, other. In visible_text, transcribe any readable labels, "
    "axis titles, or caption text. In concepts_hinted, give short names of technical "
    "concepts the figure depicts (e.g. 'linear regression', 'scatter plot'); empty if none."
)


def main():
    model_path = Path(sys.argv[1]) if len(sys.argv) > 1 else OUTPUTS_DIR / f"{settings.default_doc_id}_m2_model.json"
    limit = None
    if "--limit" in sys.argv:
        limit = int(sys.argv[sys.argv.index("--limit") + 1])

    model = json.loads(model_path.read_text(encoding="utf-8"))
    figures = model["figures"]
    subject_name = subjects.name_for_subject_id(model["meta"].get("subject_id", ""))
    client = VisionClient()

    todo = [f for f in figures if f.get("image_path")]
    if limit:
        todo = todo[:limit]

    print(f"Describing {len(todo)} figure(s) with {client.model}...\n")
    for i, fig in enumerate(todo, 1):
        try:
            desc: FigureDescription = client.describe(
                fig["image_path"], PROMPT.replace("{subject}", subject_name), FigureDescription)
            fig["vision_description"] = desc.model_dump()
            tag = "info" if desc.is_informative else "decor"
            print(f"[{i}/{len(todo)}] {fig['id']} p{fig['page']} "
                  f"({tag}/{desc.figure_type}): {desc.summary[:90]}")
        except Exception as e:
            fig["vision_description"] = {"error": str(e)}
            print(f"[{i}/{len(todo)}] {fig['id']} FAILED: {e}")

    out = OUTPUTS_DIR / f"{model['meta']['doc_id']}_figures_described.json"
    out.write_text(json.dumps(figures, indent=2, ensure_ascii=False),
                   encoding="utf-8")
    print(f"\nSaved -> {out}")


if __name__ == "__main__":
    main()