import streamlit as st
import os
import sys
import json
from datetime import datetime


# Правильные импорты
from modulus.transcriber import Transcriber
from modulus.video_to_audio import process_client_video
from modulus.stage1_create_raw_json import create_stage1_json
from modulus.stage2_create_estimate import stage2_create_estimate
from modulus.estimate_to_xlsx import estimate_to_xlsx

st.set_page_config(
    page_title="Agent Estimate",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Agent Estimate")
st.markdown("**Автоматическая генерация смет на основе записей**")

# Сессионное состояние
if "transcription" not in st.session_state:
    st.session_state.transcription = None
if "stage1_data" not in st.session_state:
    st.session_state.stage1_data = None
if "estimate" not in st.session_state:
    st.session_state.estimate = None

# --- Sidebar ---
with st.sidebar:
    st.header("Параметры")
    client_name = st.text_input("Название клиента", "Штурм")
    project_type = st.selectbox("Тип проекта", ["ИМ_1", "ИМ_2", "Другой"])
    if project_type == "Другой":
        project_type = st.text_input("Укажите тип проекта")

# --- Главное окно ---
tab1, tab2, tab3 = st.tabs(["📤 Загрузка", "🔄 Обработка", "📋 Смета"])

with tab1:
    st.subheader("Загрузка записи")
    uploaded_file = st.file_uploader(
        "Видео или аудио файл",
        type=["mp4", "mov", "avi", "mkv", "mp3", "wav", "m4a"]
    )

    if st.button("🚀 Обработать файл", type="primary"):
        if uploaded_file:
            with st.spinner("Конвертация и транскрипция..."):
                # Сохраняем файл
                os.makedirs("temp", exist_ok=True)
                file_path = f"temp/{uploaded_file.name}"
                with open(file_path, "wb") as f:
                    f.write(uploaded_file.getbuffer())

                # Обработка
                if uploaded_file.type.startswith("video"):
                    audio_path = process_client_video(file_path)
                else:
                    audio_path = file_path

                transcriber = Transcriber()
                transcription = transcriber.transcribe(audio_path)

                st.session_state.transcription = transcription
                st.success("✅ Транскрипция завершена!")
        else:
            st.error("Пожалуйста, загрузите файл")

    if st.session_state.transcription:
        st.text_area("Транскрипция:", st.session_state.transcription, height=250)

with tab2:
    st.subheader("Генерация сметы")

    if st.session_state.transcription:
        col1, col2 = st.columns(2)

        with col1:
            if st.button("1️⃣ Stage 1 — Raw JSON", use_container_width=True):
                with st.spinner("Анализируем разговор..."):
                    data = create_stage1_json(
                        st.session_state.transcription,
                        client_name,
                        project_type
                    )
                    st.session_state.stage1_data = data
                    st.success("Stage 1 готов")

        with col2:
            if st.session_state.stage1_data and st.button("2️⃣ Создать финальную смету", type="primary",
                                                          use_container_width=True):
                with st.spinner("Генерируем смету..."):
                    estimate = stage2_create_estimate(st.session_state.stage1_data)
                    st.session_state.estimate = estimate
                    st.success("✅ Смета готова!")
    else:
        st.info("Сначала загрузите и обработайте запись")

with tab3:
    if st.session_state.estimate:
        st.subheader("Результат")
        st.json(st.session_state.estimate, expanded=False)

        # Экспорт
        if st.button("📥 Скачать Excel"):
            try:
                xlsx_path = estimate_to_xlsx(st.session_state.estimate, client_name)
                with open(xlsx_path, "rb") as f:
                    st.download_button(
                        "Скачать файл .xlsx",
                        f,
                        file_name=os.path.basename(xlsx_path),
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                    )
            except Exception as e:
                st.error(f"Ошибка экспорта: {e}")
    else:
        st.info("Смета появится здесь после обработки")

st.caption("Agent Estimate • Streamlit UI")