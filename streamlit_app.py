import io
import json
import logging
from typing import Any, Dict, List

import pandas as pd
import requests
import streamlit as st
from pypdf import PdfReader


st.set_page_config(page_title="BizRouter Press Release Dashboard", layout="wide")
logging.basicConfig(level=logging.INFO)

SYSTEM_PROMPT = (
    "너는 정부 및 기업의 보도자료 PDF 텍스트를 분석하여 핵심 정보를 구조화된 데이터로 추출하는 전문 데이터 분석가이다. "
    "입력된 보도자료 텍스트를 바탕으로 [작성자], [보도일자], [제목], [내용 요약]을 추출하고 정확한 JSON 형식으로만 응답해라. "
    "텍스트에 명시되지 않은 정보는 추측하지 말고 '확인 불가'로 처리하라."
)

USER_PROMPT_TEMPLATE = (
    "보도자료 텍스트를 분석하여 다음 JSON 형식으로 응답하시오:\n"
    "{\n"
    "  \"author\": \"작성자/기관\",\n"
    "  \"publish_date\": \"YYYY-MM-DD 또는 O년 O월 O일\",\n"
    "  \"title\": \"제목\",\n"
    "  \"summary\": \"내용 요약 (300자 이내)\"\n"
    "}`\n"
    "입력 텍스트:\n""{text}"
)


def extract_text_from_pdf(file_buffer: io.BytesIO) -> str:
    try:
        reader = PdfReader(file_buffer)
        text_parts = []
        for page in reader.pages:
            text = page.extract_text() or ""
            text_parts.append(text)
        return "\n".join(text_parts).strip()
    except Exception as e:
        logging.exception("PDF 텍스트 추출 실패")
        return ""


def call_minimax_api(minimax_key: str, bizrouter_key: str, text: str) -> Dict[str, Any]:
    endpoint = "https://api.minimax.ai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {minimax_key}",
        "Content-Type": "application/json",
    }
    if bizrouter_key:
        headers["X-BizRouter-Api-Key"] = bizrouter_key

    payload = {
        "model": "minimax-m3",
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": USER_PROMPT_TEMPLATE.format(text=text)},
        ],
        "max_tokens": 1200,
        "temperature": 0,
    }

    response = requests.post(endpoint, headers=headers, json=payload, timeout=60)
    response.raise_for_status()
    return response.json()


def parse_model_response(response_json: Dict[str, Any]) -> Dict[str, str]:
    try:
        if "choices" in response_json and len(response_json["choices"]) > 0:
            message = response_json["choices"][0].get("message", {})
            content = message.get("content", "")
        else:
            content = response_json.get("result", "")

        if not content:
            raise ValueError("모델 응답에 콘텐츠가 없습니다.")

        if isinstance(content, dict):
            result = content
        else:
            result = json.loads(content)

        return {
            "author": result.get("author", "확인 불가"),
            "publish_date": result.get("publish_date", "확인 불가"),
            "title": result.get("title", "확인 불가"),
            "summary": result.get("summary", "확인 불가"),
        }
    except Exception as e:
        logging.exception("JSON 파싱 실패")
        return {
            "author": "확인 불가",
            "publish_date": "확인 불가",
            "title": "확인 불가",
            "summary": "확인 불가",
        }


def create_download_buttons(df: pd.DataFrame) -> None:
    csv_bytes = df.to_csv(index=False).encode("utf-8-sig")
    excel_buffer = io.BytesIO()
    with pd.ExcelWriter(excel_buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="results")
    excel_buffer.seek(0)

    col1, col2 = st.columns(2)
    col1.download_button(
        label="CSV 다운로드",
        data=csv_bytes,
        file_name="press_release_data.csv",
        mime="text/csv",
    )
    col2.download_button(
        label="Excel 다운로드",
        data=excel_buffer,
        file_name="press_release_data.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


def main() -> None:
    st.title("BizRouter / MiniMax-M3 보도자료 분석 대시보드")
    st.write("여러 개의 PDF 보도자료를 업로드하여 핵심 정보를 추출하고 표 형태로 확인하세요.")

    with st.sidebar:
        st.header("API 키 입력")
        bizrouter_api_key = st.text_input("BizRouter API Key", type="password")
        minimax_api_key = st.text_input("MiniMax API Key", type="password")
        st.markdown(
            "---\n*API 키는 이 앱 세션에서만 사용되며 저장되지 않습니다.*"
        )

    uploaded_files = st.file_uploader(
        "PDF 파일을 업로드하세요 (다중 선택 가능)",
        type=["pdf"],
        accept_multiple_files=True,
    )

    if st.button("분석 시작"):
        if not bizrouter_api_key and not minimax_api_key:
            st.warning("BizRouter API Key 또는 MiniMax API Key를 입력해주세요.")
            return

        if not uploaded_files:
            st.warning("적어도 하나의 PDF 파일을 업로드해야 합니다.")
            return

        results: List[Dict[str, str]] = []
        progress_text = st.empty()
        progress_bar = st.progress(0)

        for idx, pdf_file in enumerate(uploaded_files, start=1):
            progress_text.text(f"{idx}/{len(uploaded_files)} 파일 처리 중: {pdf_file.name}")
            progress_bar.progress(int((idx - 1) / len(uploaded_files) * 100))

            try:
                file_bytes = pdf_file.read()
                text = extract_text_from_pdf(io.BytesIO(file_bytes))
                if not text:
                    raise ValueError("PDF 텍스트를 추출할 수 없습니다.")

                response_json = call_minimax_api(minimax_api_key, bizrouter_api_key, text)
                parsed = parse_model_response(response_json)
                parsed["file_name"] = pdf_file.name
                results.append(parsed)
            except Exception as exc:
                logging.exception("파일 처리 중 오류 발생")
                results.append(
                    {
                        "file_name": pdf_file.name,
                        "author": "확인 불가",
                        "publish_date": "확인 불가",
                        "title": "확인 불가",
                        "summary": f"오류: {str(exc)}",
                    }
                )

        progress_bar.progress(100)
        progress_text.text("모든 파일 처리 완료")

        df = pd.DataFrame(results)
        st.subheader("추출 결과")
        st.dataframe(df)

        create_download_buttons(df)


if __name__ == "__main__":
    main()
