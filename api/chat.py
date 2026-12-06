
import logging

import requests
from fastapi import APIRouter, HTTPException

from core.model_client import generate_answer
from schemas.chat import ChatRequest, ChatResponse


logger = logging.getLogger("uvicorn.error")
router = APIRouter(prefix="/chat", tags=["Chat"])


@router.post("", response_model=ChatResponse)
def chat(body: ChatRequest) -> ChatResponse:
    try:
        answer = generate_answer(body.message)
    except requests.Timeout as exc:
        logger.warning("Model gateway timed out")
        raise HTTPException(
            status_code=504,
            detail="The model service timed out. Please try again.",
        ) from exc
    except requests.RequestException as exc:
        logger.warning("Model gateway request failed")
        raise HTTPException(
            status_code=502,
            detail="The model service request failed.",
        ) from exc
    except ValueError as exc:
        logger.warning("Model gateway returned an invalid response")
        raise HTTPException(
            status_code=502,
            detail="The model service returned an unexpected response.",
        ) from exc

    return ChatResponse(answer=answer)