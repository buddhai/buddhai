import streamlit as st
from openai import OpenAI
import logging
import time
import re

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Streamlit secrets에서 설정한 시크릿 값을 사용
api_key = st.secrets["openai"]["api_key"]
assistant_id = st.secrets["assistant"]["id"]
vector_store_id = st.secrets["vector_store"]["id"]

# OpenAI 클라이언트 초기화
client = OpenAI(api_key=api_key)

# Thread 생성 함수
def create_thread():
    try:
        thread = client.beta.threads.create()
        return thread.id
    except Exception as e:
        logger.error(f"Thread creation failed: {str(e)}")
        return None

# 인용 마커 제거 함수
def remove_citation_markers(text):
    return re.sub(r'【\d+:\d+†source】', '', text)

# 단일 페르소나 설정
ai_persona = "스님 AI"
ai_icon = "🪷"
user_icon = "🧑🏻‍💻"

# Streamlit 페이지 설정
st.set_page_config(page_title="스님 AI", page_icon="🪷", layout="wide")

# 커스텀 CSS 추가
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Nanum+Myeongjo&display=swap');
    @import url('https://fonts.googleapis.com/css2?family=Gowun+Dodum&display=swap');

    body {
        font-family: 'Nanum Myeongjo', serif;
        background-color: #f5f0e8;
        color: #333;
    }

    .main-container {
        max-width: 900px;
        margin: auto;
        padding: 20px;
        background-color: #fff9e6;
        border-radius: 10px;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
    }

    .stChatMessage {
        font-family: 'Gowun Dodum', sans-serif;
    }

    .stTextInput > div > div > input {
        font-size: 1rem;
        padding: 10px 15px;
        border-radius: 20px;
        border: 1px solid #d1c3a6;
    }

    .stButton > button {
        font-size: 1rem;
        padding: 8px 16px;
        border-radius: 20px;
        background-color: #FEC78B;
        color: white;
        transition: all 0.3s;
    }

    .stButton > button:hover {
        background-color: #6d563d;
        transform: translateY(-2px);
    }

    .stApp {
        max-width: 900px;
        margin: 0 auto;
        padding: 20px;
    }

    .stMarkdown {
        font-size: 16px;
        line-height: 1.6;
    }

    .chat-balloon {
        background-color: #f9f9f9;
        border: 1px solid #e0e0e0;
        border-radius: 15px;
        padding: 15px;
        margin-bottom: 20px;
    }

    .user-message {
        background-color: #e6f3ff;
        border-color: #b8d3ff;
    }

    .assistant-message {
        background-color: #fff4e6;
        border-color: #f7cfa5;
    }
</style>
""", unsafe_allow_html=True)

# 제목, 로고, 초기화 버튼 정렬 수정
header_col1, header_col2, header_col3 = st.columns([1, 5, 1])  # 로고, 제목, 버튼 비율 조정
with header_col1:
    st.image("https://cdn.hyunbulnews.com/image/logo/toplogo_20241022032246.png", width=80)  # 로고 이미지
with header_col2:
    st.markdown("<h1 style='text-align: center; margin-top: 10px;'>스님 AI</h1>", unsafe_allow_html=True)  # 제목 중앙 정렬
with header_col3:
    if st.button("대화 초기화", key="reset_button"):
        st.session_state.messages = []
        st.session_state.thread_id = None
        st.session_state.initialized = False
        st.rerun()


# 초기화 버튼 추가
if st.button("대화 초기화", key="reset_button"):
    st.session_state.messages = []
    st.session_state.thread_id = None
    st.session_state.initialized = False
    st.rerun()

# 세션 상태 초기화
if "messages" not in st.session_state:
    st.session_state.messages = []
if "thread_id" not in st.session_state:
    st.session_state.thread_id = None
if "initialized" not in st.session_state:
    st.session_state.initialized = False

# Thread 초기화
if st.session_state.thread_id is None:
    st.session_state.thread_id = create_thread()

# 초기 안내 메시지 추가 (한 번만 실행되도록 수정)
if not st.session_state.initialized:
    initial_message = "모든 답은 당신 안에 있습니다. 저는 그 여정을 함께하는 스님 AI입니다. 무엇이 궁금하신가요? 🙏🏻"
    st.session_state.messages.append({"role": "assistant", "content": initial_message})
    st.session_state.initialized = True

# 채팅 메시지 표시
for message in st.session_state.messages:
    if isinstance(message, dict) and "role" in message and "content" in message:
        avatar = ai_icon if message["role"] == "assistant" else user_icon
        with st.chat_message(message["role"], avatar=avatar):
            message_style = "assistant-message" if message["role"] == "assistant" else "user-message"
            st.markdown(f"<div class='chat-balloon {message_style}'>{message['content']}</div>", unsafe_allow_html=True)
    else:
        logger.warning(f"Unexpected message format: {message}")

# 사용자 입력 처리
prompt = st.chat_input(f"{ai_persona}에게 질문하세요")
if prompt:
    if not isinstance(st.session_state.messages, list):
        st.session_state.messages = []
    
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user", avatar=user_icon):
        st.markdown(f"<div class='chat-balloon user-message'>{prompt}</div>", unsafe_allow_html=True)

    try:
        client.beta.threads.messages.create(
            thread_id=st.session_state.thread_id,
            role="user",
            content=f"사용자가 {ai_persona}과 대화하고 있습니다: {prompt}"
        )

        run_params = {
            "thread_id": st.session_state.thread_id,
            "assistant_id": assistant_id,
        }

        if vector_store_id:
            run_params["tools"] = [{"type": "file_search"}]

        logger.info(f"Creating run with params: {run_params}")
        run = client.beta.threads.runs.create(**run_params)

        with st.chat_message("assistant", avatar=ai_icon):
            message_placeholder = st.empty()
            message_placeholder.markdown("답변을 생각 중입니다...")

            full_response = ""

            while run.status not in ["completed", "failed"]:
                run = client.beta.threads.runs.retrieve(
                    thread_id=st.session_state.thread_id,
                    run_id=run.id
                )
                if run.status == "completed":
                    messages = client.beta.threads.messages.list(thread_id=st.session_state.thread_id)
                    new_message = messages.data[0].content[0].text.value
                    new_message = remove_citation_markers(new_message)
                    
                    for char in new_message:
                        full_response += char
                        time.sleep(0.02)
                        message_placeholder.markdown(f"<div class='chat-balloon assistant-message'>{full_response}▌</div>", unsafe_allow_html=True)
                    
                    message_placeholder.markdown(f"<div class='chat-balloon assistant-message'>{full_response}</div>", unsafe_allow_html=True)
                    break
                elif run.status == "failed":
                    st.error("응답 생성에 실패했습니다. 다시 시도해 주세요.")
                    logger.error(f"Run failed: {run.last_error}")
                    break
                else:
                    time.sleep(0.5)

        st.session_state.messages.append({"role": "assistant", "content": full_response})

    except Exception as e:
        logger.error(f"Error occurred: {str(e)}")
        st.error(f"오류가 발생했습니다: {str(e)}")

# 스크롤을 최신 메시지로 이동
st.markdown('<script>window.scrollTo(0, document.body.scrollHeight);</script>', unsafe_allow_html=True)
