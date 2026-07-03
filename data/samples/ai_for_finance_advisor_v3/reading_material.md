# Building a Personal Finance Advisor

In this session, we will build a Personal Finance AI Advisor that combines live market data, official government documents, and voice interaction to answer real financial questions accurately.

## Introduction to AI In Finance

Every day, billions of dollars flow through banks, insurance companies, and stock markets globally. Managing this requires extensive paperwork, complex decisions, and risk management — all of which AI is now transforming.

### AI in Action

AI is actively being applied across major sectors in finance, transforming how financial decisions are made, risks are managed, and services are delivered.

## The Problem

Imagine your parents ask you:

1. "We're buying a new laptop for ₹80,000 — how much GST will we have to pay?"
2. "Is it a good time to buy gold? What's the price right now?"
3. "What are some safe government schemes to invest in?"

You try asking an LLM — but it gives a gold price from months ago, guesses the GST rate, and makes up official-sounding investment rules that don't exist. In finance, wrong information means real money lost.

### LLM Limitations

| Question Type | Can the LLM Answer? | Why |
|---|---|---|
| Government rules (GST rates, tax rules) | Might get it right, might not | It learned from websites, not from official government documents. If a rule changed recently, it won't know. It can also make up official-sounding rules that don't exist |
| Live prices (gold, silver) | No | Prices change every minute. The LLM's knowledge is months old — it simply doesn't know today's price |

## What We'll Build

We'll build a **Personal Finance AI Advisor** that can:

1. Fetch live gold and silver prices in Indian Rupees using a financial API
2. Answer questions about GST rates, tax saving, insurance, and government schemes using official government documents (RAG)
3. Act as an AI assistant that can actually answer questions like these correctly
4. Function as an AI agent that automatically decides which source to use for each question — documents, live prices, or both
5. Support voice interaction — speak your question and hear the answer, using **AssemblyAI** (speech-to-text) and **Murf.AI Falcon** (text-to-speech)
6. Provide a text-based web UI using **Gradio**

## Teaching the LLM About Finance

The LLM doesn't have access to official Indian government documents like GST rate schedules or SEBI investment guidelines. Let's fix that using RAG — load the documents, split them into chunks, embed them into a vector store, and search by similarity.

### The Government Documents

We'll use two official Indian government PDFs as our knowledge base:

1. **SEBI Financial Education Booklet** — Published by SEBI (Securities and Exchange Board of India). Covers investments, insurance, tax saving (80C/80D), pensions, loans, government schemes, and fraud awareness. 73 pages.
2. **GST Ready Reckoner** — Published by the GST Council. Contains CGST rate schedules for all goods organized by category. GST (Goods and Services Tax) is the tax added to most products and services in India.

### Load the PDFs

We need `langchain-community` for the PDF loader and `pypdf` to parse PDF files.

```bash
!pip install -qU langchain-community pypdf
```

```python
from langchain_community.document_loaders import PyPDFLoader

pdf_urls = [
    "https://investor.sebi.gov.in/pdf/downloadable-documents/Financial%20Education%20Booklet%20-%20English.pdf",
    "https://gstcouncil.gov.in/sites/default/files/2024-02/gst-ready-reckoner-cgst-01052022.pdf",
]

all_documents = []
for url in pdf_urls:
    loader = PyPDFLoader(url)
    documents = loader.load()
    print(f"Loaded {len(documents)} pages from {url.split('/')[-1]}")
    all_documents.extend(documents)
```

<details>
<summary>**Code Explanation**</summary>

`all_documents = []` creates an empty list to store all PDF content.

`for url in pdf_urls:` loops through each PDF URL one by one.

`loader = PyPDFLoader(url)` creates a loader object for the current PDF.

`documents = loader.load()` reads the PDF and loads its content into documents.

`all_documents.extend(documents)` adds everything inside documents into all_documents. `extend()` means: "Take all items from documents and move/add them into all_documents."
</details>

### Split, Embed, and Store

We need `langchain` for core functionality, `langchain-text-splitters` for splitting documents, `langchain-huggingface` for embeddings, and `langchain-chroma` for the ChromaDB vector store.

```bash
!pip install -qU langchain langchain-text-splitters langchain-huggingface langchain-chroma
```

```python
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma

text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
chunks = text_splitter.split_documents(all_documents)
print(f"Total chunks: {len(chunks)}")

embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-mpnet-base-v2")

vector_store = Chroma(
    collection_name="finance_docs",
    embedding_function=embeddings,
    persist_directory="./chroma_langchain_db"
)
vector_store.add_documents(documents=chunks)
print("Knowledge base ready!")
```

### Testing the Search

Your parents want to buy a laptop and are wondering about the tax. Let's see if our knowledge base can find the answer:

```python
results = vector_store.similarity_search("What is the GST rate on laptops?", k=3)
for doc in results:
    source = doc.metadata.get('source', 'Unknown')
    page = doc.metadata.get('page', 'N/A')
    print(f"Source: {source} (Page {page + 1})")
    print(f"Content: {doc.page_content[:200]}...")
    print()
```

### Converting to a Tool

Now let's convert this into a tool so our agent can use it — define a function with the `@tool` decorator, and the docstring tells the agent when and how to use it.

```python
from langchain.tools import tool

@tool
def search_finance_docs(question: str) -> str:
    """Search official Indian government financial documents for rules, regulations, tax rates, investment guidance, and financial education content."""
    results = vector_store.similarity_search(question, k=3)
    if not results:
        return "No relevant information found in the knowledge base."
    context = ""
    for doc in results:
        source = doc.metadata.get('source', 'Unknown')
        page = doc.metadata.get('page', 'N/A')
        context += f"Source: {source} (Page {page + 1})\n"
        context += f"Content: {doc.page_content}\n\n"
    return context
```

## Adding Live Market Data

Our government documents contain investment rules and tax rates — not live market prices. Gold prices change every minute, and PDFs published months ago can't help with that. We need a way to fetch live data.

For live prices, we need a financial data API. **Gold-API** is a free API that provides real-time gold and silver prices directly in Indian Rupees.

### Understanding Ticker Symbols

Just like every student has a roll number, every financial asset has a **ticker symbol** — a short code that uniquely identifies it across global markets. Financial APIs use these symbols to know exactly which asset you're asking about.

| Asset | Symbol | What It Means |
|---|---|---|
| Gold | XAU | XAU is the international code for gold — X means it's not tied to any country, and AU comes from gold's Latin name Aurum |
| Silver | XAG | XAG is the international code for silver — AG comes from silver's Latin name Argentum |

### How to Get Price in INR

To get the price in Indian Rupees, we make a GET request to Gold-API's `/price` endpoint with the symbol and currency:

```
https://api.gold-api.com/price/XAU/INR
```

The API returns a JSON response like:

```json
{"currency":"INR","currencySymbol":"₹","exchangeRate":93.1258,"name":"Gold","price":436685.51951953105,"symbol":"XAU","updatedAt":"2026-04-06T11:31:16Z","updatedAtReadable":"a few seconds ago"}
```

<MultiLineNote>
The price is per troy ounce (about 31.1 grams) — we'll convert to per gram in our code.
</MultiLineNote>

### Fetching Live Gold Price in Indian Rupees

```python
import requests

url = "https://api.gold-api.com/price/XAU/INR"
response = requests.get(url)
data = response.json()

price_per_gram = data["price"] / 31.1035
print(f"Gold: ₹{price_per_gram:.2f} per gram")
```

We got the live gold price in rupees per gram. Now let's wrap this into a tool that handles multiple assets.

### Fetching Market Price of Asset

```python
@tool
def get_market_price(asset: str) -> str:
    """Get current market price for a financial asset in Indian Rupees. Pass one of: gold, silver."""
    symbols = {
        "gold": "XAU",
        "silver": "XAG",
    }
    symbol = symbols.get(asset.lower())
    if not symbol:
        return "Supported assets: gold, silver"

    url = f"https://api.gold-api.com/price/{symbol}/INR"
    response = requests.get(url)
    if response.status_code == 200:
        data = response.json()
        price = data.get("price")
        if price:
            price_per_gram = price / 31.1035
            return f"{asset.title()}: ₹{price_per_gram:.2f} per gram (₹{price:.2f} per troy ounce). Source: Gold-API"
    return f"Could not fetch price for {asset}"
```

## The Full AI Advisor

We now have two tools — `search_finance_docs` for official government documents and `get_market_price` for live market prices.

But right now, you'd need to know which tool to call for each question. And some questions need **both tools** — "I want to buy a gold chain — what's the current gold price and how much GST will I pay?" needs the live gold price AND the GST rate from the government documents. We need something that can look at a question, decide which tools to use, and combine the results.

A **LangChain agent** can look at a question, decide which tools to call, and combine the results — we'll bring both tools together under one agent.

### Initializing the Model

We need `langchain-google-genai` to use the Gemini model.

```bash
!pip install -qU langchain-google-genai
```

```python
from langchain.chat_models import init_chat_model
from langchain.agents import create_agent
from google.colab import userdata

api_key = userdata.get('GEMINI_API_KEY')

model = init_chat_model(
    "google_genai:gemini-2.5-flash",
    api_key=api_key,
)
```

### Initializing the Prompt and Agent

```python
system_prompt = """You are a Personal Finance AI Advisor for Indian citizens.

You have access to these tools:
- search_finance_docs: Search official Indian government documents for GST rates,
  investment guidance, tax saving options, and financial education
- get_market_price: Get live market prices for gold and silver in Indian Rupees

Help the user by looking up the relevant data using your tools and giving clear,
specific answers with actual numbers and rates. Always mention the source of
your information. All monetary values should be in Indian Rupees (₹) unless
specified otherwise.
"""

agent = create_agent(
    model=model,
    tools=[search_finance_docs, get_market_price],
    system_prompt=system_prompt,
)
```

### Invoking the Agent

```python
response = agent.invoke({
    "messages": [{"role": "user", "content": "What is the current gold price?"}]
})
print(response["messages"][-1].content)

response = agent.invoke({
    "messages": [{"role": "user", "content": "I want to buy a gold chain. What's the current gold price and how much GST will I pay?"}]
})
print(response["messages"][-1].content)
```

## Building the UI

A Gradio interface turns this into a web app anyone can use — wrap the agent in a function, connect it to input and output components.

### Adding Gradio Package

We need the `gradio` package for the UI.

```bash
!pip install -qU gradio
```

### Gradio UI

```python
import gradio as gr

def finance_advisor(question):
    response = agent.invoke({"messages": [{"role": "user", "content": question}]})
    return response["messages"][-1].content

demo = gr.Interface(
    fn=finance_advisor,
    inputs=gr.Textbox(lines=2, placeholder="Ask a finance question...", label="Question"),
    outputs=gr.Textbox(lines=10, label="Answer"),
    title="Personal Finance AI Advisor",
    description="Ask about gold prices, silver prices, GST rates, tax saving options, and more.",
)
demo.launch(debug=True)
```

## Adding Voice Interaction

Our advisor works — but right now, the user has to type every question and read the answer. A real financial advisor talks to you. Let's make our assistant more realistic by adding voice — speak your question, hear the answer.

For this, we need two things:

1. **Speech to Text** — convert the user's voice recording into text, so the agent can understand it
2. **Text to Speech** — convert the agent's text answer into audio, so the user can hear it

We already built both of these in the Interview Assistant — **AssemblyAI** for speech-to-text and **Murf.AI Falcon** for text-to-speech. Let's use the same setup here.

### Initial Code

The initial code already includes audio functions we built in the Interview Assistant — adapted for Gradio:

`speech_to_text(audio_path)` — Same AssemblyAI function from the Interview Assistant, converts audio to text.

`text_to_speech(text)` — Same Murf.AI Falcon API, but instead of streaming base64 chunks (Flask), it saves the MP3 to a temporary file and returns the path (since Gradio's `gr.Audio` accepts a file path).

### Processing Audio Input

Now we need a function that takes audio input, converts it to text, passes it through the agent, and converts the answer back to audio:

```python
def finance_advisor_voice(audio):
    if audio is None:
        return "No audio recorded.", "Please record your question first.", None
    question = speech_to_text(audio)
    response = agent.invoke({"messages": [{"role": "user", "content": question}]})
    answer = response["messages"][-1].content
    audio_path = text_to_speech(answer)
    return question, answer, audio_path
```

### Build the Voice UI

Gradio's `gr.Audio` component with `type="filepath"` gives us a file path to the audio — which is exactly what `speech_to_text` expects. We allow both microphone recording and file upload as input sources:

```python
voice_demo = gr.Interface(
    fn=finance_advisor_voice,
    inputs=gr.Audio(sources=["microphone", "upload"], type="filepath", label="Ask your question"),
    outputs=[
        gr.Textbox(label="Your Question (transcribed)"),
        gr.Textbox(lines=10, label="Answer"),
        gr.Audio(label="Answer (audio)"),
    ],
    title="Personal Finance AI Advisor (Voice)",
    description="Speak your finance question and get both a text and audio response.",
)

voice_demo.launch(debug=True, share=True)
```

<MultiLineNote>
`share=True` generates a public `https://xxxxx.gradio.live` link. To use the microphone, open this link directly in your browser — microphone recording doesn't work inside Colab's embedded frame. You can also upload a pre-recorded audio file instead.
</MultiLineNote>

## Try It Yourself

Our advisor can handle a lot more than just gold prices and GST rates. Here are some questions to try — each one uses a different part of the knowledge base:

1. My parents earn ₹12 lakh a year. How can they pay less tax legally?
2. My family only has health insurance. What other types of insurance should we consider?
3. My grandmother doesn't trust banks. What safe government schemes can she invest in?
4. Someone called my dad saying he won a lottery and asked for his bank details. Is this a scam?
5. My mom wants to buy silver bangles. What's the current silver price?
6. I want to buy a laptop for ₹80,000. What's the GST, and is gold a better investment right now?