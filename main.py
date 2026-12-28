import streamlit as st
from deep_translator import GoogleTranslator
import os
from groq import Groq
from langchain_groq import ChatGroq
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.chains.combine_documents import create_stuff_documents_chain
from langchain_core.prompts import ChatPromptTemplate
from langchain.chains import create_retrieval_chain
from langchain_community.vectorstores import FAISS
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from dotenv import load_dotenv
import time
import subprocess
import pandas as pd
import plotly.express as px
import plotly.graph_objs as go
import io
from transformers import pipeline
from youtube_transcript_api import YouTubeTranscriptApi
import graphviz
import math
import pickle
import warnings
import speech_recognition as sr
from pydub import AudioSegment
import requests
import retrying
import sys
from serpapi import GoogleSearch
from datetime import datetime, timedelta
import pytz

import os
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"

# Suppress specific warnings
warnings.filterwarnings("ignore", category=UserWarning, module="transformers.pipelines.text_classification")
warnings.filterwarnings("ignore", category=RuntimeWarning, module="pydub.utils")

# Load environment variables
load_dotenv()
groq_api_key = os.getenv('GROQ_API_KEY')
serpapi_key = os.getenv('SERPAPI_KEY')
st.set_page_config(page_title="FusionForge AI - Data Science Hub", layout="wide")

# Initialize Groq client and LLM
client = Groq(api_key=groq_api_key)
llm = ChatGroq(groq_api_key=groq_api_key, model_name="llama-3.3-70b-versatile")

# Smart input classifier (BERT-based) - Initialize once
@st.cache_resource
def load_classifier():
    return pipeline("text-classification", model="bert-base-uncased", top_k=None)

classifier = load_classifier()

# Custom language dictionary for deep-translator
lang_dict = {
    'en': 'English',
    'hi': 'Hindi',
    'te': 'Telugu',
}

def classify_input(user_input):
    """Classify input type using BERT for dynamic routing."""
    scores = classifier(user_input)[0]
    if "youtube.com" in user_input.lower() or "youtu.be" in user_input:
        return "YouTube Summarizer"
    elif any(char in user_input for char in ["=", "(", ")", "print"]):
        return "Python Interpreter"
    elif "?" in user_input:
        return "Chatbot" if "vectors" not in st.session_state else "Q&A using LLM"
    return "Chatbot"

def execute_python_code(code):
    """Execute Python code using the installed Python interpreter."""
    try:
        # Update the path to your Python executable
        python_exe = r"C:\Users\adira\AppData\Local\Programs\Python\Python311\python.exe"

        # Use subprocess to run the code
        process = subprocess.Popen(
            [python_exe, "-c", code],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            shell=False
        )

        # Communicate with the process (with timeout)
        stdout, stderr = process.communicate(timeout=100)

        if process.returncode == 0:
            return stdout
        else:
            return f"Error:\n{stderr}"
    except subprocess.TimeoutExpired:
        process.kill()
        return "Error: Execution timed out after 100 seconds"
    except Exception as e:
        return f"Error: {str(e)}"

def get_real_time_data(query):
    """Fetch real-time data using SerpAPI for non-time-specific queries."""
    params = {
        "engine": "google",
        "q": query,
        "api_key": serpapi_key
    }
    try:
        search = GoogleSearch(params)
        results = search.get_dict()
        if "organic_results" in results and len(results["organic_results"]) > 0:
            return chr(10).join(f"- {r.get('title','')}: {r.get('snippet','')} ({r.get('link','')})" for r in results["organic_results"][:20] if r.get("snippet")) or None
        elif "knowledge_graph" in results:
            return results["knowledge_graph"].get("description", "No description found.")
        else:
            return None
    except Exception as e:
        return None

def get_current_time_in_india():
    """Get the current time in India (IST, UTC+5:30)."""
    ist = pytz.timezone('Asia/Kolkata')
    current_time = datetime.now(ist)
    return current_time.strftime("%I:%M %p on %A, %B %d, %Y IST")

def get_response_stream(user_message, chat_history):
    """Stream chatbot response with real-time data when needed."""
    # Normalize the user message for keyword matching
    user_message_lower = user_message.lower().strip()
    
    # Keywords for real-time data
    real_time_keywords = ["current", "latest", "today", "yesterday", "tomorrow", "tonight", "now", "real-time", "price", "weather", "news", "what is", "who is", "talking about", "who won", "winner", "won", "match", "t20", "cricket", "score", "result", "man of the match", "player of the match", "live score", "election", "stock"]
    time_keywords = ["time right now", "current time", "what time is it"]

    # Check for time-specific queries
    if any(keyword in user_message_lower for keyword in time_keywords):
        current_time = get_current_time_in_india()
        user_message = f"The current time in India is {current_time}. {user_message}"
    # Check for other real-time data needs
    elif any(keyword in user_message_lower for keyword in real_time_keywords):
        _now_ist = datetime.now(pytz.timezone('Asia/Kolkata')); _date_str = (_now_ist - timedelta(days=1) if 'yesterday' in user_message_lower else _now_ist + timedelta(days=1) if 'tomorrow' in user_message_lower else _now_ist).strftime('%d %B %Y'); _teams = ' '.join(t for t in ['india', 'sri lanka', 'australia', 'england', 'pakistan', 'new zealand', 'south africa', 'west indies', 'bangladesh', 'afghanistan'] if t in user_message_lower); _search_query = (f'cricket T20I {_teams} {_date_str} result scorecard player of the match ESPNcricinfo Cricbuzz' if any(k in user_message_lower for k in ['match', 't20', 'cricket', 'won', 'winner', 'score']) else user_message_lower.replace('yesterday', _date_str).replace('tomorrow', _date_str).replace('tonight', _date_str).replace('today', _date_str)); real_time_data = get_real_time_data(_search_query)
        if real_time_data and len(str(real_time_data).strip()) > 40:
            user_message = f"SEARCH RESULTS (the ONLY source for real-time facts; search query was: {_search_query}): {chr(10)}{real_time_data}{chr(10)}{chr(10)}Question: {user_message}{chr(10)}Answer using ONLY facts explicitly present in the search results above. Never invent or guess scores, names, venues, dates, winners or weather. If a requested detail is not in the results, say you could not verify that detail."
        else:
            _msg = "I could not verify that from live search results right now, so I will not guess. Please try again in a moment."; st.markdown(_msg); return _msg

    # Build message history
    messages = [
        {"role": "system", "content": f"You are a precise, concise assistant. Current date and time in India: {datetime.now(pytz.timezone('Asia/Kolkata')).strftime('%A, %d %B %Y, %I:%M %p IST')}. Yesterday, today and tomorrow are relative to this date. For real-time or recent events you MUST use ONLY the SEARCH RESULTS provided in the user message and cite only facts present there; never invent scores, names, venues, dates, winners or weather. If search results are missing or a detail is not in them, say you could not verify it instead of guessing. Use conversation history (last 50 messages) as memory: follow-ups/clarifications refer to previous questions, combine context and never answer a follow-up in isolation."},
        *chat_history,
        *st.session_state.get("chat_history", [])[-50:], {"role": "user", "content": user_message}
    ]
    stream = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=messages, temperature=0.1,
        max_tokens=10000,
        stream=True
    )
    response_holder = st.empty()
    response = ""
    for chunk in stream:
        content = chunk.choices[0].delta.content or ""
        response += content
        response_holder.markdown(response)
    return response

def vector_embedding(uploaded_files):
    if uploaded_files:
        # Save uploaded files to a temporary directory
        temp_dir = "temp_docs"
        os.makedirs(temp_dir, exist_ok=True)
        for uploaded_file in uploaded_files:
            with open(os.path.join(temp_dir, uploaded_file.name), "wb") as f:
                f.write(uploaded_file.getbuffer())

        # Load documents
        loaders = []
        for file_path in os.listdir(temp_dir):
            if file_path.endswith(".pdf"):
                loaders.append(PyPDFLoader(os.path.join(temp_dir, file_path)))
            elif file_path.endswith(".txt"):
                loaders.append(TextLoader(os.path.join(temp_dir, file_path)))

        docs = []
        for loader in loaders:
            docs.extend(loader.load())

        # Split documents into chunks
        text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
        final_documents = text_splitter.split_documents(docs)

        # Generate embeddings and create FAISS vector store
        embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001")
        vectors = FAISS.from_documents(final_documents, embeddings)

        # Store vectors in session state
        st.session_state.vectors = vectors
        st.session_state.docs = final_documents

        # Clean up temporary files
        for file_path in os.listdir(temp_dir):
            os.remove(os.path.join(temp_dir, file_path))
        os.rmdir(temp_dir)


def download_youtube_audio(url):
    """Download YouTube audio for transcription if no subtitles exist."""
    try:
        from yt_dlp import YoutubeDL
        ydl_opts = {
            'format': 'bestaudio/best',
            'outtmpl': 'temp_audio.%(ext)s',
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'wav',
                'preferredquality': '192',
            }],
        }
        with YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
        return 'temp_audio.wav'
    except Exception as e:
        return None

def transcribe_audio(audio_file):
    """Transcribe audio using speech recognition."""
    recognizer = sr.Recognizer()
    try:
        audio = AudioSegment.from_wav(audio_file)
        audio.export("temp_audio_segment.wav", format="wav")
        with sr.AudioFile("temp_audio_segment.wav") as source:
            audio_data = recognizer.record(source)
            text = recognizer.recognize_google(audio_data)
        os.remove("temp_audio_segment.wav")
        return text
    except Exception as e:
        return f"Error transcribing audio: {str(e)}"

@retrying.retry(wait_fixed=2000, stop_max_attempt_number=3)
def translate_text(text, source_lang, target_lang):
    """Translate text with retry mechanism."""
    return GoogleTranslator(source=source_lang, target=target_lang).translate(text)

def summarize_youtube_advanced(url, output_lang='en'):
    """Advanced YouTube summarization with translation and audio support."""
    video_id = url.split("v=")[1].split("&")[0] if "v=" in url else url.split("/")[-1]
    cache_file = f"transcript_cache_{video_id}.pkl"
    TPM_LIMIT = 5000  # Tokens per minute limit
    TOKENS_PER_REQUEST = 4000  # Safe per-request limit
    CHUNK_SIZE = 2000  # Smaller chunk size for translation

    if os.path.exists(cache_file):
        with open(cache_file, 'rb') as f:
            transcript_data = pickle.load(f)
            transcript = transcript_data["transcript"]
            lang = transcript_data["lang"]
    else:
        try:
            transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)
            transcript = None
            lang = None
            for t in transcript_list:
                if t.language_code == 'en':
                    transcript = t.fetch()
                    lang = 'en'
                    break
            if not transcript:
                transcript = transcript_list.find_transcript(['hi', 'en', 'es', 'fr']).fetch()
                lang = transcript_list.find_transcript(['hi', 'en', 'es', 'fr']).language_code
        except Exception:
            audio_file = download_youtube_audio(url)
            if audio_file:
                transcript_text = transcribe_audio(audio_file)
                transcript = [{"text": transcript_text, "start": 0}]
                lang = 'en'
                os.remove(audio_file)
            else:
                return {"error": "No subtitles or audio available.", "summary": None, "concepts": [], "mindmap": None}

        if transcript:
            with open(cache_file, 'wb') as f:
                pickle.dump({"transcript": transcript, "lang": lang}, f)

    full_text = " ".join([entry["text"] for entry in transcript])
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=CHUNK_SIZE, chunk_overlap=200)
    chunks = text_splitter.split_text(full_text)

    try:
        english_chunks = []
        for chunk in chunks:
            english_chunk = translate_text(chunk, lang, 'en')
            english_chunks.append(english_chunk)
        english_text = " ".join(english_chunks)
    except Exception as e:
        st.warning(f"Translation to English failed: {str(e)}. Using original text.")
        english_text = full_text

    summary_prompt = f"""
You’re an expert crafting an engaging, educational summary of a YouTube video transcript for curious learners. Analyze the text and present it in a captivating way.

<Transcript>
{english_text[:4000]}
</Transcript>

Provide your response in this format:
- **Video Title**: State the likely title or main focus (infer from content if unknown).
- **Objective**: What’s the video’s goal or purpose in 1-2 sentences?
- **What It’s About**: Describe the topic or narrative in 2-3 sentences—make it intriguing!
- **Core Idea & Summary**: Sum up the big idea and key takeaway in 2-3 sentences.
- **Quick Points**: Share 6-8 bullet points with fascinating facts or insights from the video.

Keep the total response under 1000 words. If the transcript is incomplete, add: "Note: Limited data may miss some gems!"
"""
    try:
        summary_response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": summary_prompt}],
            temperature=0.5,
            max_tokens=2000
        )
        english_summary = summary_response.choices[0].message.content.strip()
    except Exception as e:
        return {"error": f"Summary generation failed: {str(e)}", "summary": None, "concepts": [], "mindmap": None}

    try:
        if output_lang != 'en':
            summary = translate_text(english_summary, 'en', output_lang)
        else:
            summary = english_summary
    except Exception as e:
        st.warning(f"Translation to {lang_dict[output_lang]} failed: {str(e)}. Using English summary.")
        summary = english_summary

    concept_prompt = f"""
You’re a detective of ideas, uncovering the coolest concepts in a YouTube transcript for eager students. Extract the most gripping elements from the text.

<Transcript>
{english_text[:4000]}
</Transcript>

List few standout concepts as short, catchy phrases (10-20 words each):
- Concept 1
- Concept 2
- Concept 3
- Concept 4
- Concept 5
- Concept 6

Focus on unique, thought-provoking ideas or terms. If data’s thin, list 5-8 concepts and note: "Sparse transcript—digging deeper next time!"
"""
    try:
        concept_response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": concept_prompt}],
            temperature=0.5,
            max_tokens=1500
        )
        concepts = concept_response.choices[0].message.content.strip().split('\n')[:5]
    except Exception as e:
        concepts = []

    def generate_mindmap():
        graph = graphviz.Graph('mindmap', engine='circo')
        graph.attr('graph', overlap='false', splines='true', ranksep='1.5', nodesep='0.5')
        graph.node(video_id, f"Video: {video_id}", style='filled', fillcolor='white', color='black', shape='circle', fontsize='16')
        for i, concept in enumerate(concepts):
            graph.node(f"concept_{i}", concept, style='filled', fillcolor='lightblue', shape='box', width='2', height='0.5', fontsize='12')
            graph.edge(video_id, f"concept_{i}", len='2.0')
        return graph

    transcript_text = "\n".join([f"{entry['start']}s: {entry['text']}" for entry in transcript[:50]])
    segment_prompt = f"""
You’re a storyteller breaking a YouTube transcript into thrilling chapters for learners. Divide it into 5-10 key segments with timestamps and vivid summaries.

<Transcript>
{transcript_text}
</Transcript>

Format your response:
- **Segment 1**: [start time]s - A 1-2 sentence hook capturing its essence (max 100 words).
- **Segment 2**: [start time]s - A 1-2 sentence hook capturing its essence (max 100 words).
- **Segment 3** (if applicable): [start time]s - A 1-2 sentence hook capturing its essence (max 100 words).

If fewer than 2 segments, say: "Too short—needs more meat for a saga!" Keep it lively and concise.
"""
    try:
        segment_response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": segment_prompt}],
            temperature=0.5,
            max_tokens=2000
        )
        segments = segment_response.choices[0].message.content.strip().split('\n')
    except Exception as e:
        segments = []
    
    try:
        if output_lang != 'en':
            translated_segments = [translate_text(seg, 'en', output_lang) for seg in segments]
        else:
            translated_segments = segments
    except Exception as e:
        st.warning(f"Translation of segments failed: {str(e)}. Using English segments.")
        translated_segments = segments

    return {
        "error": None,
        "summary": summary,
        "concepts": concepts,
        "mindmap_func": generate_mindmap,
        "segments": translated_segments,
        "language": output_lang
    }

# Visualization Functions
def get_related_content(topic, visualization_type):
    try:
        client = Groq(api_key=groq_api_key)
        prompts = {
            "Block Flowchart": f"List 6-7 precise technical keywords for {topic} that can be used in a flowchart. Ensure they are sequential and logically connected.",
            "Pie Chart": f"List 5-6 key components or categories for {topic} that can be represented in a pie chart. Ensure they are distinct and cover the main aspects. Provide only the keywords or very short phrases, no full sentences.",
            "Activity Diagram": f"Describe the main steps or activities involved in {topic} in a sequential manner. Provide 6-7 steps, each described in 4-5 words. Format each step as 'Step number. Description'.",
            "Sequence Diagram": f"Identify the main entities or actors involved in {topic} and describe their interactions in 6-7 steps. Each step should be described in the format 'Actor1 -> Actor2: Interaction'. Ensure the interactions are clear and sequential.",
            "Class Diagram": f"List 5-6 main classes related to {topic} with 2-3 attributes each. Format each strictly as 'ClassName: attribute1, attribute2, attribute3' with a colon and space between class name and attributes. Return only properly formatted lines.",
            "Object Diagram": f"List 5-6 specific object instances for {topic} with their values. Format as 'ClassName:InstanceName: value1, value2'.",
            "Use Case Diagram": f"List 5-6 main use cases for {topic} with associated actors. Format each strictly as 'Actor: Use Case' with a colon and space between actor and use case. Return only properly formatted lines.",
            "Data Flow Diagram": f"List 6-7 data flow steps for {topic}. Format as 'Source -> Destination: Data'.",
        }
        prompt = prompts.get(visualization_type, f"List 5-6 key keywords for {topic}, not full sentences.")
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}]
        )
        content = response.choices[0].message.content.strip().split('\n')
        if visualization_type == "Activity Diagram":
            keywords = [item.split('. ')[1].strip() if '. ' in item else item.strip() for item in content if item.strip()]
        elif visualization_type in ["Sequence Diagram", "Data Flow Diagram"]:
            keywords = [item.strip() for item in content if '->' in item]
        elif visualization_type in ["Class Diagram", "Object Diagram", "Use Case Diagram"]:
            keywords = [item.strip() for item in content if ': ' in item and item.strip()]
        else:
            keywords = [item.strip() for item in content if item.strip()]
        return keywords
    except Exception as e:
        st.error(f"Error generating content: {e}")
        return []

def create_block_flowchart(topic, keywords):
    graph = graphviz.Digraph('block_flowchart', engine='dot')
    graph.attr(rankdir='TB')
    graph.attr('node', shape='box', style='filled', fillcolor='lightyellow')
    graph.attr('edge', color='black', arrowhead='vee')
    graph.attr(size='12,12')
    graph.node('root', topic, shape='oval', fillcolor='white', color='black')
    for i, keyword in enumerate(keywords, 1):
        graph.node(f'node_{i}', keyword, fillcolor='lightblue')
        if i == 1:
            graph.edge('root', f'node_{i}')
        else:
            graph.edge(f'node_{i-1}', f'node_{i}')
    return graph

def create_colorful_pie_chart(topic, components):
    colors = [
        'rgb(255, 99, 132)', 'rgb(54, 162, 235)', 'rgb(255, 206, 86)',
        'rgb(75, 192, 192)', 'rgb(153, 102, 255)', 'rgb(255, 159, 64)'
    ]
    total = len(components)
    values = [100/total] * total
    fig = go.Figure(data=[go.Pie(
        labels=components,
        values=values,
        marker_colors=colors[:len(components)],
        textinfo='label+percent',
        textposition='inside',
        insidetextorientation='radial'
    )])
    fig.update_layout(
        title=f'Key Components of {topic}',
        title_x=0.5,
        height=800,
        width=1000,
        autosize=True
    )
    return fig

def create_activity_diagram(topic, steps):
    graph = graphviz.Digraph('activity_diagram', engine='dot')
    graph.attr(rankdir='TB')
    graph.attr('node', shape='box', style='filled', fillcolor='lightgreen')
    graph.attr('edge', color='black', arrowhead='vee')
    graph.attr(size='10,10')
    graph.node('start', 'Start', shape='oval', fillcolor='white', color='black')
    for i, step in enumerate(steps, 1):
        graph.node(f'step_{i}', step, fillcolor='lightblue')
        if i == 1:
            graph.edge('start', f'step_{i}')
        else:
            graph.edge(f'step_{i-1}', f'step_{i}')
    graph.node('end', 'End', shape='oval', fillcolor='white', color='black')
    graph.edge(f'step_{len(steps)}', 'end')
    return graph

def create_sequence_diagram(topic, interactions):
    graph = graphviz.Digraph('sequence_diagram', engine='dot')
    graph.attr(rankdir='LR')
    graph.attr('node', shape='box', style='filled', fillcolor='lightblue')
    graph.attr('edge', color='black', arrowhead='vee')
    graph.attr(size='10,10')
    actors = set()
    for interaction in interactions:
        parts = interaction.split(' -> ')
        if len(parts) == 2:
            actors.add(parts[0])
            actors.add(parts[1].split(':')[0])
    for actor in actors:
        graph.node(actor, actor, shape='ellipse', fillcolor='white', color='black')
    for interaction in interactions:
        parts = interaction.split(' -> ')
        if len(parts) == 2:
            actor1, actor2_interaction = parts
            actor2, interaction_label = actor2_interaction.split(': ')
            graph.edge(actor1, actor2, label=interaction_label)
    return graph

def create_class_diagram(topic, classes):
    graph = graphviz.Digraph('class_diagram', engine='dot')
    graph.attr(rankdir='TB')
    graph.attr('node', shape='record', style='filled', fillcolor='lightyellow')
    graph.attr('edge', color='black')
    graph.attr(size='12,12')
    valid_classes = False
    for i, class_info in enumerate(classes):
        try:
            if ': ' in class_info:
                class_name, attributes = class_info.split(': ', 1)
                attr_formatted = attributes.replace(', ', r'\l')
                node_label = "{" + class_name + "|" + attr_formatted + r'\l}'

                graph.node(f'class_{i}', node_label)
                valid_classes = True
        except ValueError:
            continue
    if not valid_classes:
        st.warning("No valid classes generated. Expected format: 'ClassName: attribute1, attribute2, attribute3'")
        return None
    return graph

def create_object_diagram(topic, objects):
    graph = graphviz.Digraph('object_diagram', engine='dot')
    graph.attr(rankdir='LR')
    graph.attr('node', shape='record', style='filled', fillcolor='lightblue')
    graph.attr('edge', color='black')
    graph.attr(size='12,12')
    valid_objects = False
    for i, object_info in enumerate(objects):
        try:
            parts = object_info.split(':')
            if len(parts) >= 3:
                class_name, instance_name, values = parts[0], parts[1], ':'.join(parts[2:])
                values = values[:40] + '...' if len(values) > 40 else values
                values = values.replace(', ', r'\l')
                node_label = "{" + instance_name + ":" + class_name + "|" + values + r'\l}'

                graph.node(f'obj_{i}', node_label)
                valid_objects = True
        except ValueError:
            continue
    if not valid_objects:
        st.warning("No valid objects generated. Expected format: 'ClassName:InstanceName: value1, value2'")
        return None
    return graph

def create_use_case_diagram(topic, use_cases):
    graph = graphviz.Digraph('use_case_diagram', engine='dot')
    graph.attr(rankdir='LR', nodesep='1.5', ranksep='2.0')
    graph.attr('node')
    graph.attr('edge', color='black')
    graph.attr(size='20,20')
    actors = set()
    cases = {}
    for uc in use_cases:
        try:
            if ': ' in uc:
                actor, case = uc.split(': ', 1)
                case = case[:25] + '...' if len(case) > 25 else case
                actors.add(actor)
                cases[case] = cases.get(case, []) + [actor]
        except ValueError:
            continue
    if not actors or not cases:
        st.warning("No valid use cases generated. Expected format: 'Actor: Use Case'")
        return None
    for actor in actors:
        graph.node(actor, actor, shape='stickman', fillcolor='white')
    for i, case in enumerate(cases.keys()):
        graph.node(f'uc_{i}', case, shape='oval', style='filled', fillcolor='lightgreen')
    for case, case_actors in cases.items():
        for actor in case_actors:
            graph.edge(actor, f'uc_{list(cases.keys()).index(case)}')
    return graph

def create_data_flow_diagram(topic, flows):
    graph = graphviz.Digraph('data_flow_diagram', engine='dot')
    graph.attr(rankdir='LR')
    graph.attr('node', shape='box', style='filled', fillcolor='lightblue')
    graph.attr('edge', color='black', arrowhead='vee')
    graph.attr(size='12,12')
    entities = set()
    for flow in flows:
        source, rest = flow.split(' -> ')
        dest, data = rest.split(': ', 1)
        entities.add(source)
        entities.add(dest)
        graph.edge(source, dest, label=data)
    for entity in entities:
        if "Process" in entity:
            graph.node(entity, entity, shape='circle', fillcolor='lightyellow')
        else:
            graph.node(entity, entity)
    return graph

def visualize_csv_data(df, visualization_type):
    numerical_cols = df.select_dtypes(include=['int64', 'float64']).columns.tolist()
    categorical_cols = df.select_dtypes(include=['object', 'category']).columns.tolist()

    if visualization_type == "Bar Chart":
        st.subheader("Bar Chart")
        x_axis = st.selectbox("Select X-axis", df.columns)
        y_axis = st.selectbox("Select Y-axis", df.columns)
        fig = px.bar(df, x=x_axis, y=y_axis, title=f"Bar Chart of {x_axis} vs {y_axis}")
        st.plotly_chart(fig)

    elif visualization_type == "Line Chart":
        st.subheader("Line Chart")
        x_axis = st.selectbox("Select X-axis", df.columns)
        y_axis = st.selectbox("Select Y-axis", df.columns)
        fig = px.line(df, x=x_axis, y=y_axis, title=f"Line Chart of {x_axis} vs {y_axis}")
        st.plotly_chart(fig)

    elif visualization_type == "Scatter Plot":
        st.subheader("Scatter Plot")
        x_axis = st.selectbox("Select X-axis", df.columns)
        y_axis = st.selectbox("Select Y-axis", df.columns)
        fig = px.scatter(df, x=x_axis, y=y_axis, title=f"Scatter Plot of {x_axis} vs {y_axis}")
        st.plotly_chart(fig)

    elif visualization_type == "Pie Chart":
        st.subheader("Pie Chart")
        column = st.selectbox("Select Column", df.columns)
        fig = px.pie(df, names=column, title=f"Pie Chart of {column}")
        st.plotly_chart(fig)

    elif visualization_type == "Histogram":
        st.subheader("Histogram")
        if numerical_cols:
            column = st.selectbox("Select Numerical Column", numerical_cols)
            fig = px.histogram(df, x=column, title=f"Histogram of {column}")
            st.plotly_chart(fig)
        else:
            st.warning("No numerical columns available for histogram.")

    elif visualization_type == "Box Plot":
        st.subheader("Box Plot")
        if numerical_cols:
            y_axis = st.selectbox("Select Numerical Column (Y-axis)", numerical_cols)
            x_axis = st.selectbox("Select Categorical Column (X-axis, optional)", [None] + categorical_cols)
            if x_axis:
                fig = px.box(df, x=x_axis, y=y_axis, title=f"Box Plot of {y_axis} by {x_axis}")
            else:
                fig = px.box(df, y=y_axis, title=f"Box Plot of {y_axis}")
            st.plotly_chart(fig)
        else:
            st.warning("No numerical columns available for box plot.")

    elif visualization_type == "Heatmap (Correlation Matrix)":
        st.subheader("Heatmap (Correlation Matrix)")
        if numerical_cols:
            if len(numerical_cols) > 1:
                corr_matrix = df[numerical_cols].corr()
                fig = px.imshow(corr_matrix, text_auto=True, aspect="auto", title="Correlation Matrix Heatmap")
                st.plotly_chart(fig)
            else:
                st.warning("Need at least two numerical columns to create a correlation matrix.")
        else:
            st.warning("No numerical columns available for heatmap.")

    elif visualization_type == "Area Chart":
        st.subheader("Area Chart")
        x_axis = st.selectbox("Select X-axis", df.columns)
        y_axis = st.selectbox("Select Y-axis", df.columns)
        fig = px.area(df, x=x_axis, y=y_axis, title=f"Area Chart of {x_axis} vs {y_axis}")
        st.plotly_chart(fig)

    elif visualization_type == "Violin Plot":
        st.subheader("Violin Plot")
        if numerical_cols:
            y_axis = st.selectbox("Select Numerical Column (Y-axis)", numerical_cols)
            x_axis = st.selectbox("Select Categorical Column (X-axis, optional)", [None] + categorical_cols)
            if x_axis:
                fig = px.violin(df, x=x_axis, y=y_axis, title=f"Violin Plot of {y_axis} by {x_axis}", box=True, points="all")
            else:
                fig = px.violin(df, y=y_axis, title=f"Violin Plot of {y_axis}", box=True, points="all")
            st.plotly_chart(fig)
        else:
            st.warning("No numerical columns available for violin plot.")
            
    # Contact Page
def contact_page():
    st.markdown('<div class="main-content">', unsafe_allow_html=True)
    st.markdown("<h2>Contact Us</h2>", unsafe_allow_html=True)
    
    # Project Statement
    st.markdown("""
    **FusionForge AI**: A cutting-edge platform designed to revolutionize data science workflows. By seamlessly integrating advanced AI capabilities, this project empowers users to code, visualize, analyze, and summarize multimedia content with unparalleled efficiency. From real-time data insights to intuitive visualizations, FusionForge AI is your ultimate companion for data-driven innovation.
    """, unsafe_allow_html=True)

    # Team Details
    st.markdown("<h3>Our Team</h3>", unsafe_allow_html=True)
    
    # Guide Details
    st.markdown("""
    **Our Guide:**  
    Ms. Nasra Fatima  
    Assistant Professor, KGRCET
    """, unsafe_allow_html=True)

    # Member Details
    st.markdown("""
    **Team Members:**  
    1. **Abhishek Shukla** (21QM1A0501)  
    2. **Aditya Raj** (21QM1A0502)  
    3. **Alapati Hari Priya** (21QM1A0504)  
    4. **Banoor Nagasree** (21QM1A0518)  
    5. **Madasu Vaishnav Kumar** (21QM1A0566)  
    """, unsafe_allow_html=True)

    # Credits
    st.markdown("""
    **Credits:**  
    FusionForge AI was brought to life through the relentless dedication and innovative spirit of our team under the guidance of Ms. Nasra Fatima. Each member played a pivotal role in shaping the project together, we’ve created a platform that stands as a testament to teamwork and excellence in data science.
    """, unsafe_allow_html=True)

    # Acknowledgment
    st.markdown("""
    **Acknowledgment:**  
    We, the team behind FusionForge AI, extend our heartfelt gratitude to K G Reddy College of Engineering and Technology (KGRCET) for providing us with the resources, support, and academic environment to bring this project to fruition. We are deeply indebted to our guide, Ms. Nasra Fatima, Assistant Professor at KGRCET, whose mentorship and expertise guided us through every challenge. We also thank our peers, faculty, and the institution for fostering an atmosphere of innovation that inspired us to push the boundaries of data science with this project.
    """, unsafe_allow_html=True)
    
    st.markdown('</div>', unsafe_allow_html=True)

qa_prompt = ChatPromptTemplate.from_template(
    """
    You’re a master explainer making documents exciting for students. Use the provided text to answer or summarize with flair and curiosity-piquing details.

    <Document>
    {context}
    </Document>

    User Question: {input}

    For summaries, use this format:
    - **Document Title**: Guess the title or main focus from the content.
    - **Objective**: What’s the document aiming to achieve in 1-2 sentences?
    - **What It’s About**: Paint the topic in 2-3 sentences—hook the reader!
    - **Core Idea & Summary**: Capture the essence and takeaway in 2-3 sentences.
    - **Quick Points**: List 4-5 intriguing facts or highlights as bullet points.

    For specific questions, answer directly with zest, weaving in 2-3 fun facts if possible, under 200 words. If no answer exists, say: "No juicy details here—try another question!"
    """
)


# Main App Logic
def main():
    # Sidebar
    st.sidebar.header("Options")
    functionality = st.sidebar.selectbox(
        "Choose a Mode",
        ["Homepage", "Q&A using LLM", "Chatbot", "Python Interpreter", "Visualizer", "YouTube Summarizer","Contact"],
        index=0
    )

    # Clear previous content by using a container
    content_area = st.container()

    with content_area:
        if functionality == "Homepage":
            try:
                # Read the contents of index.html
                with open('index.html', 'r') as f:
                    html = f.read()
                
                # Read and inline style.css
                with open('style.css', 'r') as f:
                    css = f.read()
                html = html.replace('<link rel="stylesheet" href="style.css">', f'<style>{css}</style>')
                
                # Read and inline script.js
                with open('script.js', 'r') as f:
                    js = f.read()
                html = html.replace('<script src="script.js"></script>', f'<script>{js}</script>')
                
                # Render the custom HTML in Streamlit
                st.components.v1.html(html, height=800, scrolling=True)
            except FileNotFoundError as e:
                st.error(f"File not found: {e}")
            except Exception as e:
                st.error(f"Error rendering homepage: {e}")

        elif functionality == "Q&A using LLM":
            st.sidebar.header("Upload Documents")
            uploaded_files = st.sidebar.file_uploader(
                "Upload PDF or TXT files", type=["pdf", "txt"], accept_multiple_files=True
            )

            # Automatically generate embeddings when files are uploaded
            if uploaded_files:
                with st.spinner("Generating embeddings..."):
                    vector_embedding(uploaded_files)
                st.sidebar.success("Vector Store DB Is Ready!")
            st.header("Document Question Answering")
            prompt1 = st.text_input("Enter Your Question (e.g., 'Summarize the document', 'What is the main idea?')")

            if prompt1 and "vectors" in st.session_state:
                document_chain = create_stuff_documents_chain(llm, qa_prompt)
                retriever = st.session_state.vectors.as_retriever()
                retrieval_chain = create_retrieval_chain(retriever, document_chain)
                start = time.process_time()
                response = retrieval_chain.invoke({'input': prompt1})
                st.write("Response time:", time.process_time() - start)
                st.write(response['answer'])

                # Display relevant document chunks
                with st.expander("Document Similarity Search"):
                    for i, doc in enumerate(response["context"]):
                        st.write(doc.page_content)
                        st.write("--------------------------------")
            elif prompt1 and "vectors" not in st.session_state:
                st.write("Please upload documents and generate embeddings first.")

        elif functionality == "Chatbot":
            st.header("Chatbot for Data Science")
            if "chat_history" not in st.session_state:
                st.session_state.chat_history = []
            for message in st.session_state.chat_history:
                with st.chat_message(message["role"]):
                    st.write(message["content"])
            user_input = st.chat_input("Ask away (e.g., 'What’s the time right now?')")
            if user_input:
                if len(st.session_state.chat_history) > 50:
                    st.session_state.chat_history = st.session_state.chat_history[-50:]
                st.session_state.chat_history.append({"role": "user", "content": user_input})
                with st.chat_message("user"):
                    st.write(user_input)
                with st.spinner("Thinking..."):
                    response = get_response_stream(user_input, st.session_state.chat_history)
                    st.session_state.chat_history.append({"role": "assistant", "content": response})
            if st.button("Clear Chat History"):
                st.session_state.chat_history = []

        elif functionality == "Python Interpreter":
            st.header("Python Interpreter")
            code_input = st.text_area("Enter Python Code", height=200, placeholder="e.g., print('Hello, Data Science')")
            if st.button("Run Code"):
                if code_input.strip():
                    with st.spinner("Executing..."):
                        output = execute_python_code(code_input)
                    st.code(output)
                else:
                    st.warning("Please enter code to execute.")

        elif functionality == "Visualizer":
            st.header("Visualizer")
            input_type = st.radio("Choose Input Type", ["Text Input", "CSV Upload"])
            if input_type == "Text Input":
                topic = st.text_input("Enter a topic:")
                viz_type = st.selectbox("Choose Visualization",
                    ["Block Flowchart", "Pie Chart", "Activity Diagram", "Sequence Diagram",
                     "Class Diagram", "Object Diagram", "Use Case Diagram", "Data Flow Diagram"]
                )
                if st.button("Generate Visualization"):
                    if topic:
                        related_content = get_related_content(topic, viz_type)
                        if related_content:
                            st.subheader("Key Aspects:")
                            for item in related_content:
                                st.write(item)
                            if viz_type == "Block Flowchart":
                                graph = create_block_flowchart(topic, related_content)
                                st.graphviz_chart(graph)
                            elif viz_type == "Pie Chart":
                                fig = create_colorful_pie_chart(topic, related_content)
                                st.plotly_chart(fig, use_container_width=True)
                            elif viz_type == "Activity Diagram":
                                graph = create_activity_diagram(topic, related_content)
                                st.graphviz_chart(graph)
                            elif viz_type == "Sequence Diagram":
                                graph = create_sequence_diagram(topic, related_content)
                                st.graphviz_chart(graph)
                            elif viz_type == "Class Diagram":
                                graph = create_class_diagram(topic, related_content)
                                if graph:
                                    st.graphviz_chart(graph)
                            elif viz_type == "Object Diagram":
                                graph = create_object_diagram(topic, related_content)
                                if graph:
                                    st.graphviz_chart(graph)
                            elif viz_type == "Use Case Diagram":
                                graph = create_use_case_diagram(topic, related_content)
                                if graph:
                                    st.graphviz_chart(graph)
                            elif viz_type == "Data Flow Diagram":
                                graph = create_data_flow_diagram(topic, related_content)
                                st.graphviz_chart(graph)
                        else:
                            st.error("Could not generate content.")
                    else:
                        st.error("Please enter a topic.")
            elif input_type == "CSV Upload":
                st.subheader("CSV Data Visualization")
                uploaded_file = st.file_uploader("Upload a CSV file", type=["csv"])
                if uploaded_file is not None:
                    df = pd.read_csv(uploaded_file)
                    st.write("Preview of the uploaded data:")
                    st.write(df.head())
                    csv_viz_type = st.selectbox("Choose Visualization for CSV Data",
                        ["Bar Chart", "Line Chart", "Scatter Plot", "Pie Chart",
                         "Histogram", "Box Plot", "Heatmap (Correlation Matrix)",
                         "Area Chart", "Violin Plot"]
                    )
                    visualize_csv_data(df, csv_viz_type)

        elif functionality == "YouTube Summarizer":
            st.header("YouTube Summarizer")
            url = st.text_input("Enter YouTube URL", placeholder="e.g., https://www.youtube.com/watch?v=xyz")
            output_lang = st.selectbox("Select Output Language", list(lang_dict.keys()), format_func=lambda x: lang_dict[x])
            generate_mindmap = st.checkbox("Generate Mindmap", value=False)
            if st.button("Summarize Video"):
                if url:
                    with st.spinner("Fetching and analyzing..."):
                        result = summarize_youtube_advanced(url, output_lang)
                    if result["error"]:
                        st.error(result["error"])
                    else:
                        st.subheader(f"Summary (Language: {lang_dict[result['language']]})")
                        st.markdown(result["summary"])
                        st.subheader("Key Concepts")
                        for concept in result["concepts"]:
                            st.write(f"- {concept}")
                        if generate_mindmap:
                            st.subheader("Mindmap")
                            st.graphviz_chart(result["mindmap_func"]())
                        st.subheader("Segmented Summary")
                        for segment in result["segments"]:
                            st.write(segment)
                else:
                    st.warning("Please enter a valid YouTube URL.")
                st.markdown('</div>', unsafe_allow_html=True)
        elif functionality == "Contact":
                contact_page()

if __name__ == "__main__":
    main()
