import json

import httpx
import pytest
from fastapi import HTTPException
from pydantic import SecretStr

from knowledge_agent.core.config import Settings
from knowledge_agent.services.ai import ResearchAIClient


def test_hosted_gateway_uses_source_only_answer_without_opt_in(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail_if_called(*_args: object, **_kwargs: object) -> None:
        pytest.fail("A hosted request was sent without explicit consent.")

    monkeypatch.setattr(httpx, "post", fail_if_called)
    client = ResearchAIClient(Settings(ai_backend="vercel_gateway", embedding_dimensions=12))
    evidence = [
        {
            "source_id": "source-1",
            "document": "report.pdf",
            "location": "page 1",
            "text": "The report concludes that revenue increased by 12%.",
        }
    ]

    result = client.answer("What did the report conclude?", evidence)

    assert result["claims"] == [
        {"text": "The report concludes that revenue increased by 12%.", "source_ids": ["source-1"]}
    ]
    assert client.model_name() == "source-only evidence search"


def test_hosted_gateway_uses_structured_output_and_no_training_flag(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, object] = {}
    answer = {
        "claims": [{"text": "Revenue increased by 12%.", "source_ids": ["source-1"]}],
        "insufficient_evidence": False,
    }

    class Response:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict[str, object]:
            return {"choices": [{"message": {"content": json.dumps(answer)}}]}

    def fake_post(url: str, **kwargs: object) -> Response:
        captured["url"] = url
        captured.update(kwargs)
        return Response()

    monkeypatch.setattr(httpx, "post", fake_post)
    client = ResearchAIClient(
        Settings(
            ai_backend="vercel_gateway",
        )
    )
    evidence = [
        {
            "source_id": "source-1",
            "document": "report.pdf",
            "location": "page 1",
            "text": "The report concludes that revenue increased by 12%.",
        }
    ]

    result = client.answer(
        "What changed?",
        evidence,
        use_hosted_ai=True,
        gateway_token="request-oidc-token",
    )

    assert result == answer
    assert captured["url"] == "https://ai-gateway.vercel.sh/v1/chat/completions"
    assert captured["headers"]["Authorization"] == "Bearer request-oidc-token"
    request = captured["json"]
    assert request["model"] == "meta/muse-ember-1.1"
    assert request["providerOptions"]["gateway"]["disallowPromptTraining"] is True
    assert request["response_format"]["json_schema"]["strict"] is True
    source_enum = request["response_format"]["json_schema"]["schema"]["properties"]["claims"][
        "items"
    ]["properties"]["source_ids"]["items"]["enum"]
    assert source_enum == ["source-1"]
    sent_content = json.loads(request["messages"][1]["content"])
    assert sent_content["evidence"] == [
        {"source_id": "source-1", "text": "The report concludes that revenue increased by 12%."}
    ]
    assert "document" not in sent_content["evidence"][0]
    assert "location" not in sent_content["evidence"][0]


def test_hosted_gateway_rejects_invalid_model_json(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class Response:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict[str, object]:
            return {"choices": [{"message": {"content": "not valid JSON"}}]}

    monkeypatch.setattr(httpx, "post", lambda *_args, **_kwargs: Response())
    client = ResearchAIClient(
        Settings(
            ai_backend="vercel_gateway",
            ai_gateway_api_key=SecretStr("test-gateway-key"),
        )
    )
    evidence = [
        {
            "source_id": "source-1",
            "document": "report.pdf",
            "location": "page 1",
            "text": "Evidence.",
        }
    ]

    with pytest.raises(HTTPException) as error:
        client.answer("What does this say?", evidence, use_hosted_ai=True)

    assert error.value.status_code == 502
    assert (
        error.value.detail
        == "The hosted model returned an invalid response. Retry or use source-only mode."
    )
