# lumenapi

The Python client connects to Lumen's hosted API. It requires Python 3.10 or later and a funded [Lumen API key](https://lumen.baby/api).

To install from this repository, run the following from its root:

```powershell
python -m pip install .
```

For a single prompt, pass your API key, model, and reasoning level directly:

```python
from lumenapi import ask

answer = ask(
    "Explain Python decorators.",
    api="YOUR_LUMEN_API_KEY",
    model="aroura-3.2",
    reasoning="low",
)
print(answer)
```

You can omit `api` if you set the `LUMEN_API_KEY` environment variable. Keep real keys out of shared source code.

For multi-turn conversation, include the previous messages:

```python
from lumenapi import Lumen

with Lumen() as client:
    reply = client.chat.completions.create(
        model="aroura-3.1",
        reasoning="none",
        messages=[
            {"role": "user", "content": "What's the difference between a list and a tuple?"},
            {"role": "assistant", "content": "Lists are mutable. Tuples are immutable."},
            {"role": "user", "content": "Show me a short example."},
        ],
    )
    print(reply.choices[0].message.content)
    print(reply.usage)
```

Choose `aroura-3.1` or `aroura-3.2`. Reasoning can be `none`, `low`, or `high`. High reasoning requires an eligible paid Lumen plan or developer access. Lumen sets temperature on the server.

The client raises `LumenAPIError` for API or connection failures. The exception includes the HTTP status and API error code when available.

## Publishing

The GitHub Actions workflow builds the wheel and source distribution, checks package metadata, and tests the installed wheel. The build runs on pull requests and pushes to the main branch.

Create the GitHub Actions environment named `pypi` in the repository settings. Restrict deployments to the `main` branch. Register the following values in [PyPI Trusted Publishing](https://pypi.org/manage/account/publishing/).

| Field | Value |
| --- | --- |
| PyPI project | `lumenapi` |
| GitHub owner | `lumenaica` |
| Repository | `lumenapi` |
| Workflow filename | `workflow.yml` |
| GitHub environment | `pypi` |

When ready to release, open **Actions → Build and publish lumenapi → Run workflow** on `main` and enable **Publish this version to PyPI**. The publish job authenticates through GitHub OIDC. Use a new version in `pyproject.toml` for each subsequent release.
