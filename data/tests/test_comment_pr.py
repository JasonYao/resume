import json
import os
from pathlib import Path
import subprocess


SCRIPT = Path(__file__).resolve().parents[2] / "bin" / "comment_pr"


def test_attachment_uploads_use_github_token(tmp_path):
  fake_bin = tmp_path / "bin"
  fake_bin.mkdir()
  request_log = tmp_path / "requests.log"
  curl = fake_bin / "curl"
  curl.write_text(
    """#!/usr/bin/env python3
import json
import os
import sys

args = sys.argv[1:]
url = next((arg for arg in reversed(args) if arg.startswith("http")), "")
if "uploads.github.com/user-attachments" in url:
  with open(os.environ["REQUEST_LOG"], "a") as log:
    log.write(json.dumps(args) + "\\n")
  print(json.dumps({"url": "https://example.test/attachment.png"}))
  print("201")
elif "/pulls" in url:
  print(json.dumps([{"number": 42, "head": {"ref": os.environ["GITHUB_REF_NAME"], "repo": {"full_name": os.environ["GITHUB_REPOSITORY"]}}}]))
"""
  )
  curl.chmod(0o755)

  (tmp_path / "ats-summary.json").write_text(
    json.dumps({"parsers": [{"parser": "test", "version": "1.0", "score": 1.0, "duration_seconds": 0.01}]})
  )
  for file_name in (
    "Resume_Jason_Yao.png",
    "Resume_Jason_Yao_flowers.png",
    "Resume_Jason_Yao_layer_1_background.png",
    "Resume_Jason_Yao_layer_2_flowers.png",
    "Resume_Jason_Yao_layer_3_top-section-and-totoro.png",
    "Resume_Jason_Yao_layer_4_columns.png",
    "Resume_Jason_Yao_layer_5_foreground.png",
  ):
    (tmp_path / file_name).touch()

  result = subprocess.run(
    [str(SCRIPT)],
    cwd=tmp_path,
    capture_output=True,
    text=True,
    env={
      **os.environ,
      "PATH": f"{fake_bin}:{os.environ['PATH']}",
      "REQUEST_LOG": str(request_log),
      "GITHUB_API_URL": "https://api.github.test",
      "GITHUB_REF_NAME": "dependabot/uv/example",
      "GITHUB_REPOSITORY": "JasonYao/resume",
      "GITHUB_REPOSITORY_OWNER": "JasonYao",
      "GITHUB_REPOSITORY_ID": "123",
      "GITHUB_TOKEN": "workflow-token",
      "ARTIFACT_URL": "https://github.test/artifacts",
    },
  )

  assert result.returncode == 0, result.stderr
  requests = [json.loads(line) for line in request_log.read_text().splitlines()]
  assert len(requests) == 7
  assert all("Authorization: token workflow-token" in request for request in requests)
