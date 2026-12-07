from fastapi import APIRouter, HTTPException, Request
from ..rag.schemas import Answer, Question
from ..rag.service import InvalidQuestion, RagUnavailable

router = APIRouter(prefix='/rag', tags=['Ask the filings'])


@router.get('/status')
def status(request: Request):
    return request.app.state.rag.status()


@router.post('/ask', response_model=Answer)
def ask(question: Question, request: Request):
    try:
        return request.app.state.rag.ask(question, request.app.state.engine)
    except InvalidQuestion as exc:
        raise HTTPException(422, str(exc)) from exc
    except RagUnavailable as exc:
        raise HTTPException(503, str(exc)) from exc
