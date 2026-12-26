import re
import subprocess
import sys
from pathlib import Path

from lettuce.stages import STAGES

PAGE_STAGES = Path(__file__).parents[1] / "frontend" / "src" / "shared" / "stages.ts"


def test_the_page_names_the_same_stages_in_the_same_order():
    found = re.findall(r"key: '(\w+)', name: '(\w+)'", PAGE_STAGES.read_text(encoding="utf-8"))
    assert found == [(stage.key, stage.name) for stage in STAGES]


def test_serving_does_not_need_what_only_training_uses():
    code = (
        "import sys, lettuce.cli, lettuce.api.app;"
        "print({'torch', 'pandas', 'sklearn', 'scipy'} & set(sys.modules))"
    )
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert done.stdout.strip() == "set()"
