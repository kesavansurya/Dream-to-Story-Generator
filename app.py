
import os
import json
import base64
import requests
import streamlit as st
from dotenv import load_dotenv

# Load API key and model configuration
load_dotenv()

API_KEY = os.getenv("OPENROUTER_API_KEY")
TEXT_MODEL = os.getenv("TEXT_MODEL", "openai/gpt-4.1-mini")
IMAGE_MODEL = os.getenv(
    "IMAGE_MODEL",
    "openai/gpt-image-2.6-flare"
)

BASE_URL = "https://openrouter.ai/api/v1"

st.set_page_config(
    page_title="Dream to Story AI",
    page_icon="🌙",
    layout="wide"
)

st.title("🌙 Dream to Story Generator")
st.subheader("Transform your dreams into magical stories")

st.markdown(
    "Describe your dream. Let Generative AI turn it "
    "into a beautiful story with characters and illustrations."
)

# Check API key
if not API_KEY:
    st.error("OpenRouter API key not found. Check your .env file.")
    st.stop()

# API headers
HEADERS = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json"
}


def generate_story(dream, genre, length, style):

    prompt = f"""
You are a professional creative storyteller.

Transform the following dream into an original,
interesting and imaginative story.

DREAM:
{dream}

GENRE: {genre}
STORY LENGTH: {length}
WRITING STYLE: {style}

Create the following output:

1. An attractive story title.
2. A complete story with beginning, middle and ending.
3. Three main characters with their names,
   physical appearances and personalities.
4. A detailed visual prompt for one important
   scene from the story.

Return ONLY valid JSON using this structure:

{{
    "title": "Story title",
    "story": "Complete story",
    "characters": [
        {{
            "name": "Character name",
            "appearance": "Physical appearance",
            "personality": "Personality"
        }}
    ],
    "scene_prompt": "Detailed image generation prompt"
}}

Do not include Markdown code fences.
"""

    payload = {
        "model": TEXT_MODEL,
        "messages": [
            {
                "role": "system",
                "content": "You are an expert creative storyteller. Return valid JSON only."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        "temperature": 0.9,
        "max_tokens": 4000
    }

    response = requests.post(
        f"{BASE_URL}/chat/completions",
        headers=HEADERS,
        json=payload,
        timeout=180
    )

    if not response.ok:
        raise RuntimeError(
            f"Story API error {response.status_code}: {response.text}"
        )

    result = response.json()
    content = result["choices"][0]["message"]["content"]

    # Handle models that wrap JSON in Markdown fences
    content = content.strip()

    if content.startswith("```"):
        content = content.split("\n", 1)[1]
        content = content.rsplit("```", 1)[0]

    return json.loads(content)


def generate_illustration(image_prompt):

    payload = {
        "model": IMAGE_MODEL,
        "prompt": (
            image_prompt
            + ". Beautiful cinematic fantasy storybook illustration, "
              "high detail, atmospheric lighting, professional digital art, "
              "wide composition, no text or watermark."
        ),
        "aspect_ratio": "16:9",
        "quality": "medium",
        "n": 1
    }

    response = requests.post(
        f"{BASE_URL}/images",
        headers=HEADERS,
        json=payload,
        timeout=240
    )

    if not response.ok:
        raise RuntimeError(
            f"Image API error {response.status_code}: {response.text}"
        )

    result = response.json()
    images = result.get("data", [])

    if not images:
        raise RuntimeError("No image was returned by the API.")

    image_data = images[0].get("b64_json")

    if image_data:
        return base64.b64decode(image_data)

    image_url = images[0].get("url")

    if image_url:
        image_response = requests.get(
            image_url,
            timeout=120
        )
        image_response.raise_for_status()
        return image_response.content

    raise RuntimeError("The API response did not contain image data.")


# Sidebar
with st.sidebar:
    st.header("⚙️ Story Settings")

    genre = st.selectbox(
        "Choose your genre",
        [
            "Fantasy",
            "Adventure",
            "Horror",
            "Mystery",
            "Science Fiction",
            "Romance",
            "Fairy Tale",
            "Thriller"
        ]
    )

    length = st.selectbox(
        "Story length",
        [
            "Short (300-500 words)",
            "Medium (500-800 words)",
            "Long (800-1200 words)"
        ]
    )

    style = st.selectbox(
        "Writing style",
        [
            "Magical and imaginative",
            "Emotional and realistic",
            "Dark and mysterious",
            "Cinematic",
            "Children's storybook"
        ]
    )

    generate_image = st.checkbox(
        "Generate AI illustration",
        value=True
    )

# Main input
dream = st.text_area(
    "🌌 Describe your dream",
    height=180,
    placeholder=(
        "Example: I was flying above a magical city. "
        "The sky was purple, and a mysterious dragon "
        "was following me..."
    )
)

if st.button("✨ Generate My Dream Story", type="primary"):

    if not dream.strip():
        st.warning("Please describe your dream first.")

    else:
        try:
            with st.spinner("🧠 AI is creating your story..."):

                data = generate_story(
                    dream,
                    genre,
                    length,
                    style
                )

            st.session_state["story_data"] = data
            st.session_state["dream"] = dream

            st.success("Your dream story is ready!")

        except requests.RequestException as e:
            st.error(f"Network error: {e}")

        except json.JSONDecodeError:
            st.error(
                "The AI returned invalid JSON. "
                "Please try generating the story again."
            )

        except Exception as e:
            st.error(f"Error: {e}")


# Display generated story
if "story_data" in st.session_state:

    data = st.session_state["story_data"]

    st.divider()

    st.header(f"📖 {data['title']}")

    st.subheader("Your Dream Story")
    st.write(data["story"])

    st.divider()

    st.subheader("👥 Main Characters")

    for character in data["characters"]:

        with st.expander(character["name"]):

            st.write(
                "**Appearance:** "
                + character["appearance"]
            )

            st.write(
                "**Personality:** "
                + character["personality"]
            )

    st.divider()

    # Image generation
    if generate_image:

        if st.button("🎨 Generate Story Illustration"):

            try:
                with st.spinner(
                    "Creating your dream world..."
                ):

                    image_bytes = generate_illustration(
                        data["scene_prompt"]
                    )

                st.session_state["story_image"] = image_bytes

                st.success("Illustration generated!")

            except Exception as e:
                st.error(f"Image generation failed: {e}")

    if "story_image" in st.session_state:

        st.subheader("🎨 AI Story Illustration")

        st.image(
            st.session_state["story_image"],
            use_container_width=True
        )

        st.download_button(
            "Download Illustration",
            data=st.session_state["story_image"],
            file_name="dream_illustration.png",
            mime="image/png"
        )

    # Download story
    story_text = f"""
{data['title']}

{data['story']}

CHARACTERS:

"""

    for character in data["characters"]:
        story_text += f"""
{character['name']}

Appearance: {character['appearance']}

Personality: {character['personality']}

"""

    st.download_button(
        "📥 Download Your Story",
        data=story_text,
        file_name="my_dream_story.txt",
        mime="text/plain"
    )

st.divider()

st.caption("Dream to Story AI | Powered by OpenRouter")
