import asyncio
import io
import os
import shutil
import zipfile
import edge_tts
import pysrt
import streamlit as st

# កំណត់ចំណងជើងទំព័រ Web
st.set_page_config(page_title="SRT to Khmer Voice Converter", page_icon="🎙️")
st.title("🎙️ កម្មវិធីបំប្លែង SRT ទៅជាសំឡេងខ្មែរ (TTS)")
st.write("សូម Upload ឯកសារ .srt រួចជ្រើសរើសសំឡេងដើម្បីចាប់ផ្ដើម។")

# ១. បង្កើត UI សម្រាប់ជ្រើសរើស សំឡេង ប្រុស ឬ ស្រី
voice_option = st.selectbox(
    "សូមជ្រើសរើសសំឡេង (Select Voice):",
    ("សំឡេងបុរស (km-KH-PisethNeural)", "សំឡេងនារី (km-KH-SreymomNeural)"),
)

VOICE = (
    "km-KH-PisethNeural"
    if "បុរស" in voice_option
    else "km-KH-SreymomNeural"
)

# ២. កន្លែងបញ្ចូល File SRT
uploaded_file = st.file_uploader(
    "សូមជ្រើសរើសឯកសារ SRT (Upload SRT File):", type=["srt"]
)


# អនុគមន៍ជំនួយសម្រាប់ដំណើរការ Async នៅក្នុង Streamlit
async def process_srt_to_voice(subs, voice_name, progress_bar, status_text):
    output_folder = "khmer_voice_chunks"

    # បង្កើត folder ថ្មី ឬលុប folder ចាស់ចោលបើមាន
    if os.path.exists(output_folder):
        shutil.rmtree(output_folder)
    os.makedirs(output_folder)

    total_subs = len(subs)

    for index, sub in enumerate(subs, start=1):
        text = sub.text.replace("\n", " ")
        file_name = f"{index:03d}.mp3"
        file_path = os.path.join(output_folder, file_name)

        # ធ្វើការបំប្លែងសំឡេង
        communicate = edge_tts.Communicate(text, voice_name)
        await communicate.save(file_path)

        # បង្ហាញ Progress នៅលើ UI
        percent_complete = int((index / total_subs) * 100)
        progress_bar.progress(percent_complete)
        status_text.text(
            f"⏳ កំពុងបង្កើតសំឡេងទី {index:03d}/{total_subs:03d}: {text[:20]}..."
        )

    return output_folder


# អនុគមន៍សម្រាប់ផ្ដុំ Folder ទៅជា File ZIP ដើម្បីឱ្យ User ទាញយក (Download)
def make_zipfile(output_filename, source_dir):
    relroot = os.path.abspath(source_dir)
    with zipfile.ZipFile(output_filename, "w", zipfile.ZIP_DEFLATED) as zip:
        for root, dirs, files in os.walk(source_dir):
            for file in files:
                filename = os.path.join(root, file)
                if os.path.isfile(filename):
                    arcname = os.path.relpath(filename, relroot)
                    zip.write(filename, arcname)


# ៣. ប៊ូតុងសម្រាប់ដំណើរការ
if uploaded_file is not None:
    if st.button("🚀 ចាប់ផ្ដើមបំប្លែងទៅជាសំឡេង"):
        try:
            # អាន File SRT ពីការ Upload
            # ដោយសារ Streamlit upload មកជា Bytes យើងត្រូវបំប្លែងវាទៅជា Text សិន
            stringio = io.StringIO(uploaded_file.getvalue().decode("utf-8"))
            srt_content = stringio.read()

            # រក្សាទុកជា file បណ្ដោះអាសន្នដើម្បីឱ្យ pysrt អានបាន
            with open("temp.srt", "w", encoding="utf-8") as f:
                f.write(srt_content)

            subs = pysrt.open("temp.srt", encoding="utf-8")

            if len(subs) == 0:
                st.error("❌ ឯកសារ SRT គ្មានអត្ថបទនោះទេ។")
            else:
                st.info(f"📖 រកឃើញអត្ថបទចំនួន {len(subs)} បន្ទាត់។")

                # បង្កើត Progress bar នៅលើ Web
                progress_bar = st.progress(0)
                status_text = st.empty()

                # រត់កូដបំប្លែងសំឡេង (Async)
                output_dir = asyncio.run(
                    process_srt_to_voice(
                        subs, VOICE, progress_bar, status_text
                    )
                )

                # បង្កើត File ZIP សម្រាប់ឱ្យទាញយក
                zip_name = "khmer_voices.zip"
                make_zipfile(zip_name, output_dir)

                status_text.text("🎉 រួចរាល់ជោគជ័យ!")
                st.success("🗣️ ការបំប្លែងត្រូវបានបញ្ចប់! អ្នកអាចទាញយក Folder សំឡេងខាងក្រោម៖")

                # ៤. កន្លែងសំរាប់ទាញយក Folder សំឡេង (ជា File ZIP)
                with open(zip_name, "rb") as fp:
                    st.download_button(
                        label="📥 ទាញយក Folder សំឡេងទាំងស្រុង (ZIP File)",
                        data=fp,
                        file_name="khmer_voice_chunks.zip",
                        mime="application/zip",
                    )

                # លុប File បណ្ដោះអាសន្នចោលក្រោយពេលរួចរាល់
                if os.path.exists("temp.srt"):
                    os.remove("temp.srt")
                if os.path.exists(zip_name):
                    os.remove(zip_name)
                if os.path.exists(output_dir):
                    shutil.rmtree(output_dir)

        except Exception as e:
            st.error(f"❌ មានបញ្ហាខុសបច្ចេកទេស: {e}")