import streamlit as st
import cv2
import numpy as np
import time
import tempfile
import os
from ultralytics import YOLO
from collections import Counter
import pandas as pd
import av
from streamlit_webrtc import webrtc_streamer, RTCConfiguration, WebRtcMode

# =========================
# Sahifa konfiguratsiyasi
# =========================
st.set_page_config(
    page_title="Obyektni Aniqlash — AI Vision Pro",
    page_icon="🎯",
    layout="wide"
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
* { font-family: 'Inter', sans-serif; }

section[data-testid="stSidebar"] {
    background: linear-gradient(180deg,#0f172a,#1e293b) !important;
    border-right: 1px solid rgba(139,92,246,0.3);
}
section[data-testid="stSidebar"] * { color: #e2e8f0 !important; }

.metric-card {
    background: rgba(139,92,246,0.15);
    border: 1px solid rgba(139,92,246,0.4);
    border-radius: 12px;
    padding: 1rem;
    text-align: center;
    margin-bottom: 0.8rem;
}
.metric-value { font-size: 2rem; font-weight: 700; color: #c4b5fd; }
.metric-label { font-size: 0.85rem; color: #94a3b8; margin-top: 0.2rem; }
</style>
""", unsafe_allow_html=True)

# =========================
# Modelni yuklash
# =========================
@st.cache_resource
def load_model():
    return YOLO("yolov8n.pt")

model = load_model()
names = model.names

# =========================
# Sarlavha
# =========================
st.title("🎯 Real vaqtda obyektni aniqlash")
st.markdown("YOLOv8 asosida **Rasm**, **Video** yoki **Kamera** orqali obyekt aniqlash")

# =========================
# Sidebar sozlamalari
# =========================
with st.sidebar:
    st.markdown("## ⚙️ Sozlamalar")

    mode = st.selectbox(
        "📌 Rejimni tanlang",
        ["🖼️ Rasm", "🎬 Video", "📷 Kamera"]
    )

    conf = st.slider("🎚️ Confidence Threshold", 0.1, 1.0, 0.4, 0.05)

    selected_classes = st.multiselect(
        "🏷️ Klasslarni tanlang (bo'sh = hammasi)",
        list(names.values()),
        default=[]
    )

    st.markdown("---")
    if st.button("🏠 Bosh sahifaga qaytish"):
        st.switch_page("Home.py")

    st.markdown("---")
    st.markdown("**💡 Yordam**")
    st.markdown("""
    - Confidence: past = ko'proq aniqlash
    - 0.4 — optimal qiymat
    - Kamera uchun HTTPS kerak
    """)


# =========================
# RASM REJIMI
# =========================
if mode == "🖼️ Rasm":
    st.subheader("🖼️ Rasm Yuklash va Tahlil")

    uploaded_file = st.file_uploader(
        "Rasm yuklang (JPG, PNG, JPEG)",
        type=["jpg", "png", "jpeg"]
    )

    if uploaded_file is not None:
        file_bytes = np.frombuffer(uploaded_file.read(), np.uint8)
        image = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)

        if image is None:
            st.error("❌ Rasm o'qilmadi. Boshqa fayl yuklang.")
        else:
            with st.spinner("🔍 Tahlil qilinmoqda..."):
                start = time.time()
                results = model(image, conf=conf, verbose=False)
                elapsed = time.time() - start

            class_list = []
            for box in results[0].boxes:
                cls_id = int(box.cls[0])
                cls_name = names[cls_id]
                if selected_classes and cls_name not in selected_classes:
                    continue
                class_list.append(cls_name)

            counts = Counter(class_list)
            annotated = results[0].plot()

            col1, col2 = st.columns([3, 1])

            with col1:
                st.image(annotated, channels="BGR", use_container_width=True, caption="Natija")

            with col2:
                st.markdown("### 📊 Statistika")
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-value">{sum(counts.values())}</div>
                    <div class="metric-label">Jami obyekt</div>
                </div>
                <div class="metric-card">
                    <div class="metric-value">{round(elapsed, 2)}s</div>
                    <div class="metric-label">Ishlash vaqti</div>
                </div>
                <div class="metric-card">
                    <div class="metric-value">{len(counts)}</div>
                    <div class="metric-label">Klass soni</div>
                </div>
                """, unsafe_allow_html=True)

                if counts:
                    st.markdown("**Aniqlangan obyektlar:**")
                    df = pd.DataFrame(
                        list(counts.items()),
                        columns=["Klass", "Son"]
                    ).sort_values("Son", ascending=False)
                    st.dataframe(df, use_container_width=True, hide_index=True)

            # Yuklab olish
            _, buffer = cv2.imencode(".jpg", annotated)
            st.download_button(
                "⬇️ Natijani yuklab olish",
                buffer.tobytes(),
                file_name="detection_result.jpg",
                mime="image/jpeg"
            )

            if counts:
                st.markdown("### 📈 Grafik")
                df_chart = pd.DataFrame(
                    list(counts.items()),
                    columns=["Klass", "Son"]
                ).set_index("Klass")
                st.bar_chart(df_chart)


# =========================
# VIDEO REJIMI
# =========================
elif mode == "🎬 Video":
    st.subheader("🎬 Video Fayl Tahlili")

    uploaded_video = st.file_uploader(
        "Video yuklang (MP4, AVI, MOV)",
        type=["mp4", "avi", "mov"]
    )

    if uploaded_video is not None:
        tfile = tempfile.NamedTemporaryFile(delete=False, suffix=".mp4")
        tfile.write(uploaded_video.read())
        tfile.flush()

        cap = cv2.VideoCapture(tfile.name)

        if not cap.isOpened():
            st.error("❌ Video ochilmadi. Boshqa fayl yuklang.")
        else:
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            fps_video = cap.get(cv2.CAP_PROP_FPS) or 25

            st.info(f"📹 Video: {total_frames} kadr, {fps_video:.0f} FPS")

            col1, col2 = st.columns([3, 1])

            with col1:
                stframe = st.empty()
            with col2:
                st.markdown("### 📊 Live Statistika")
                fps_ph = st.empty()
                count_ph = st.empty()
                chart_ph = st.empty()

            progress = st.progress(0)
            stop_btn = st.button("⏹️ To'xtatish")

            frame_num = 0
            all_counts = Counter()

            while cap.isOpened() and not stop_btn:
                ret, frame = cap.read()
                if not ret:
                    break

                frame_num += 1

                # Har 2-kadrda bir aniqlash (tezlik uchun)
                if frame_num % 2 == 0:
                    start = time.time()
                    results = model(frame, conf=conf, verbose=False)
                    fps_calc = 1 / max(time.time() - start, 0.001)

                    class_list = []
                    for box in results[0].boxes:
                        cls_id = int(box.cls[0])
                        cls_name = names[cls_id]
                        if selected_classes and cls_name not in selected_classes:
                            continue
                        class_list.append(cls_name)

                    counts = Counter(class_list)
                    all_counts += counts
                    annotated = results[0].plot()

                    stframe.image(annotated, channels="BGR", use_container_width=True)

                    fps_ph.metric("⚡ FPS", f"{fps_calc:.1f}")
                    count_ph.metric("🎯 Kadrda obyekt", sum(counts.values()))

                    if counts:
                        df = pd.DataFrame(
                            list(counts.items()),
                            columns=["Klass", "Son"]
                        ).set_index("Klass")
                        chart_ph.bar_chart(df)

                if total_frames > 0:
                    progress.progress(min(frame_num / total_frames, 1.0))

            cap.release()
            os.unlink(tfile.name)

            st.success("✅ Video tahlil yakunlandi!")

            if all_counts:
                st.markdown("### 📊 Umumiy Statistika")
                df_total = pd.DataFrame(
                    list(all_counts.items()),
                    columns=["Klass", "Jami son"]
                ).sort_values("Jami son", ascending=False)
                st.dataframe(df_total, use_container_width=True, hide_index=True)
                st.bar_chart(df_total.set_index("Klass"))


# =========================
# KAMERA REJIMI
# =========================
elif mode == "📷 Kamera":
    st.subheader("📷 Real-time Kamera Aniqlash")

    st.info("""
    **⚠️ Eslatma:** Kamera rejimi faqat **HTTPS** da ishlaydi.
    - Streamlit Cloud da avtomatik ishlaydi ✅
    - Localhost da: `http://localhost:8501` da ishlaydi ✅
    """)

    class VideoProcessor:
        def __init__(self):
            self.conf = conf
            self.selected = selected_classes
            self.counts = {}
            self.fps = 0.0

        def recv(self, frame: av.VideoFrame) -> av.VideoFrame:
            img = frame.to_ndarray(format="bgr24")

            start = time.time()
            results = model(img, conf=self.conf, verbose=False)
            self.fps = 1 / max(time.time() - start, 0.001)

            class_list = []
            for box in results[0].boxes:
                cls_id = int(box.cls)
                cls_name = names.get(cls_id, "Unknown")
                if not self.selected or cls_name in self.selected:
                    class_list.append(cls_name)

            self.counts = dict(Counter(class_list))
            annotated = results[0].plot()
            return av.VideoFrame.from_ndarray(annotated, format="bgr24")

    col1, col2 = st.columns([3, 1])

    with col1:
        webrtc_ctx = webrtc_streamer(
            key="yolo-detection",
            mode=WebRtcMode.SENDRECV,
            video_processor_factory=VideoProcessor,
            rtc_configuration=RTCConfiguration({
                "iceServers": [
                    {"urls": ["stun:stun.l.google.com:19302"]},
                    {"urls": ["stun:stun1.l.google.com:19302"]},
                ]
            }),
            media_stream_constraints={"video": True, "audio": False},
            async_processing=True,
        )

    with col2:
        st.markdown("### 📊 Live Statistika")
        fps_ph = st.empty()
        obj_ph = st.empty()
        chart_ph = st.empty()
        info_ph = st.empty()

        if webrtc_ctx.video_processor:
            vp = webrtc_ctx.video_processor
            if vp.fps > 0:
                fps_ph.metric("⚡ FPS", f"{vp.fps:.1f}")
            if vp.counts:
                obj_ph.metric("🎯 Obyekt soni", sum(vp.counts.values()))
                df = pd.DataFrame(
                    list(vp.counts.items()),
                    columns=["Klass", "Son"]
                ).sort_values("Son", ascending=False)
                chart_ph.dataframe(df, use_container_width=True, hide_index=True)
                chart_ph.bar_chart(df.set_index("Klass"))
            else:
                info_ph.info("Kamera tayyor — obyekt kursatilishini kutmoqda...")
        else:
            info_ph.info("▶️ Kamerani yoqish uchun yuqoridagi tugmani bosing")

    # Live yangilash
    if webrtc_ctx.state is not None and webrtc_ctx.state.playing:
        time.sleep(0.5)
        st.rerun()
