# Language Translator Assistant
In this project, let's build a **Language Translator Assistant** using **Google Gemini API** to translate text from one language to another.

### Set Up Instructions
<details>
<summary>Click to view</summary>

<MultiLineNote> Before you begin, refer to the <a href="https://learning.ccbp.in/course?c_id=8874b642-82db-4274-8d71-b9940316db8d&s_id=fcf669b3-f01f-4e2e-ac81-9b5eea57ca20&t_id=dc1a531d-b441-4bf8-ad25-73f29fe35f28" target="_blank"><b>Cloud IDE Walkthrough</b></a> to get familiar with the environment.
</MultiLineNote>

* Create a `.env` file in your project directory and add your Gemini API key:

```
GEMINI_API_KEY=your_api_key_here
```
</details>

### Completion Instructions
<details>
<summary>Functionality to be implemented</summary>
<br/>

Your code should implement the following functionality:

* Load the `.env` file and read the Gemini API key using:

  ```python
  GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
  ```
* Initialize the Gemini client using the loaded API key.
* Complete the provided `language_translator` function that accepts a `user_prompt` and returns the translated text from the model.
* Use the `gemini-2.5-flash` model to generate the response.
* Call the `language_translator` function with a translation prompt and print the result.
* Print **only the text content** of the model's response.
</details>

### Important Note
<details>
<summary>Click to view</summary>
<br>

**The following instructions are required for the tests to pass:**

* Load the API key from `.env` using `os.getenv("GEMINI_API_KEY")`.
* Use the `google.genai` module for all Gemini API interactions.
* Complete the `language_translator` function — it must accept a `user_prompt` parameter and return only `response.text`.
* Call the function with a translation prompt and print the returned text.
* The output must display **only the translated text** — no extra formatting or labels.
</details>

### Resources
<details>
<summary>Documentation & Tutorials</summary>

* <a href="https://pypi.org/project/google-genai/" target="_blank">google-genai Documentation</a>
* <a href="https://pypi.org/project/python-dotenv/" target="_blank">python-dotenv Documentation</a>
</details>

### Submission Instructions
<details>
<summary>Click to view</summary>

* Check the implementation.
* Run your code using `python app.py`.
* Verify the output by checking the printed translation in the terminal.
* Submit your code.
</details>


---

# Multi-Language Translator Assistant
In this project, let's build a **Multi-Language Translator Assistant** using **Google Gemini API** to translate a given sentence into different languages using system instructions.

### Set Up Instructions
<details>
<summary>Click to view</summary>

<MultiLineNote> Before you begin, refer to the <a href="https://learning.ccbp.in/course?c_id=8874b642-82db-4274-8d71-b9940316db8d&s_id=fcf669b3-f01f-4e2e-ac81-9b5eea57ca20&t_id=dc1a531d-b441-4bf8-ad25-73f29fe35f28" target="_blank"><b>Cloud IDE Walkthrough</b></a> to get familiar with the environment.
</MultiLineNote>

* Create a `.env` file in your project directory and add your Gemini API key:

```
GEMINI_API_KEY=your_api_key_here
```
</details>

### Completion Instructions
<details>
<summary>Functionality to be implemented</summary>
<br/>

Your code should implement the following functionality:

* Load the `.env` file and read the Gemini API key using:

  ```python
  GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
  ```
* Initialize the Gemini client using the loaded API key.
* Define a `languages` dictionary that maps each supported language (`"Hindi"`, `"Telugu"`, `"French"`) to its corresponding translation system instruction.
* Complete the provided `language_translator` function that accepts a `question` and a `language` parameter.
* Use the `gemini-2.5-flash` model with `GenerateContentConfig` to pass the system instruction for the selected language.
* Call the `language_translator` function with a sentence and a target language, and print the result.
* Print **only the text content** of the model's response.
</details>

### Important Note
<details>
<summary>Click to view</summary>
<br>

**The following instructions are required for the tests to pass:**

* Load the API key from `.env` using `os.getenv("GEMINI_API_KEY")`.
* Use the `google.genai` module and import `types` from `google.genai` for all Gemini API interactions.
* Define a `languages` dictionary with `"Hindi"`, `"Telugu"`, and `"French"` as keys, each mapped to a translation system instruction string.
* Use `types.GenerateContentConfig` to pass the `system_instruction` for the selected language.
* Complete the `language_translator` function — it must accept `question` and `language` parameters and return only `response.text`.
* Call the function with a sentence and a target language, and print the returned text.
* The output must display **only the translated text** — no extra formatting or labels.
</details>

### Resources
<details>
<summary>Documentation & Tutorials</summary>

* <a href="https://pypi.org/project/google-genai/" target="_blank">google-genai Documentation</a>
* <a href="https://pypi.org/project/python-dotenv/" target="_blank">python-dotenv Documentation</a>
</details>

### Submission Instructions
<details>
<summary>Click to view</summary>

* Check the implementation.
* Run your code using `python app.py`.
* Verify the output by checking the printed translation in the terminal.
* Submit your code.
</details>


---

# Interactive Language Translator

In this project, let's build an **Interactive Language Translator Application** using **Google Gemini API** along with **Gradio** to translate a given sentence into multiple languages through a simple web interface.

### Set Up Instructions

<details>
<summary>Click to view</summary>

<MultiLineNote> Before you begin, refer to the <a href="https://learning.ccbp.in/course?c_id=8874b642-82db-4274-8d71-b9940316db8d&s_id=fcf669b3-f01f-4e2e-ac81-9b5eea57ca20&t_id=dc1a531d-b441-4bf8-ad25-73f29fe35f28" target="_blank"><b>Cloud IDE Walkthrough</b></a> to get familiar with the environment.
</MultiLineNote>

* Create a `.env` file in your project directory and add your Gemini API key:

```
GEMINI_API_KEY=your_api_key_here
```
* When launching the Gradio application, you **must** use the following configuration:

  ```python
  demo.launch(server_name="0.0.0.0", root_path="/gradio")
  ```

</details>

### Completion Instructions

<details>
<summary>Functionality to be implemented</summary>

<br/>

Your code should implement the following functionality:

* Load the `.env` file and read the Gemini API key using:

  ```python
  GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
  ```
* Initialize the Gemini client using the loaded API key.
* Use the provided `languages` dictionary and `language_translator` function.
* Build a Gradio interface using the component configuration:
    - **Input 1 — Sentence Textbox** — A multi-line text input to enter the sentence
    - **Input 2 — Language Selector** — A radio button group to select the target language
    - **Output — Translation Textbox** — A text box to display the translated result
  
* Pass `language_translator` as the `fn` parameter in `gr.Interface`.
* Launch the Gradio app using:

  ```python
  demo.launch(server_name="0.0.0.0", root_path="/gradio")
  ```

</details>

### Important Note

<details>
<summary>Click to view</summary>

<br>

**The following instructions are required for the tests to pass:**

* Load the API key from `.env` using `os.getenv("GEMINI_API_KEY")`.
* Use the `google.genai` module for all Gemini API interactions.
* Do not rewrite the `language_translator` function — reuse it directly as `fn` in `gr.Interface`.
* Use `lines`, `placeholder`, and `label` for Textbox components, and `choices`, `value`, and `label` for the Radio component.
* Launch the app using `demo.launch(server_name="0.0.0.0", root_path="/gradio")`.
* The output must display **only the translated text** — no extra formatting or labels.

</details>

### Resources

<details>
<summary>Documentation & Tutorials</summary>

* <a href="https://pypi.org/project/google-genai/" target="_blank">google-genai Documentation</a>
* <a href="https://www.gradio.app/docs" target="_blank">Gradio Documentation</a>
* <a href="https://pypi.org/project/python-dotenv/" target="_blank">python-dotenv Documentation</a>

</details>

### Submission Instructions

<details>
<summary>Click to view</summary>

* Check the implementation.
* Run your code using `python app.py`.
* Verify the output by entering a sentence and selecting a language in the Gradio UI.
* Submit your code.

</details>


---

# Weather Assistant with Tool Calling

In this project, let’s build a **Weather Assistant** using Python that leverages the **Groq LLM API** with **tool (function) calling** to fetch real-time weather information from the **OpenWeather API**.


## Set Up Instructions

<details>
<summary>Click to view</summary>

* Have API keys and credentials ready for:

  * Groq API  
  * OpenWeather API

* Create a `.env` file in your project directory and add your Groq API key:

```
GROQ_API_KEY="your_api_key_here"
```
<MultiLineNote> Before you begin, refer to the <a href="https://learning.ccbp.in/course?c_id=8874b642-82db-4274-8d71-b9940316db8d&s_id=fcf669b3-f01f-4e2e-ac81-9b5eea57ca20&t_id=dc1a531d-b441-4bf8-ad25-73f29fe35f28" target="_blank"><b>Cloud IDE Walkthrough</b></a> to get familiar with the environment.
</MultiLineNote>
</details>


## Completion Instructions

<details>
<summary>Functionality to be implemented</summary>
<br/>

Your code should implement the following functionality:

* Securely configure and access the Groq API key from a `.env` file.
* Initialize the Groq client for chat completions.
* Define a `get_weather` function that:
  * Calls the OpenWeather API.
  * Returns temperature and weather description for a given city.
* Register the `get_weather` function as a **tool** that the LLM can invoke.
* Provide a system prompt instructing the model to use the weather tool when required.
* Send a user query asking about the weather of a city.
* Detect whether the model chooses to:
  * Respond directly, or
  * Call the `get_weather` function.
* If a tool call is requested:
  * Extract arguments from the model response.
  * Call the `get_weather` function with the extracted city.
  * Send the tool’s response back to the model.
* Generate and display the final natural-language response from the assistant.

</details>


## Example Usage

<details>
<summary>Click to view</summary>
<br/>

Use the following input to test your application:

```
User Query:
What's the weather in Hyderabad?
```

Expected behavior:

* The model identifies that weather data is required.
* The `get_weather` function is invoked automatically.
* The assistant returns a human-readable weather summary.

</details>


## Important Note

<details>
<summary>Click to view</summary>

**The following instructions are required for the tests to pass:**

* You must use the `groq` Python client for LLM interaction.
* You must define and expose the `get_weather` function as a tool.
* Tool calling must be handled programmatically using:
  * `tool_calls`
  * Function argument parsing
* The API key **must be read from the `.env` file** using environment variables.
* The final output must display **only the assistant’s final response**, not raw tool data or debug logs.

</details>

## Resources

<details>
<summary>Documentation & Tutorials</summary>

* <a href="https://console.groq.com/docs" target="_blank">Groq Documentation</a>
* <a href="https://openweathermap.org/api" target="_blank">OpenWeather API Documentation</a>
* <a href="https://pypi.org/project/python-dotenv/" target="_blank">python-dotenv Documentation</a>

</details>


## Submission Instructions

<details>
<summary>Click to view</summary>

* Ensure your implementation follows all the instructions mentioned above.
* Verify that tool calling works correctly.
* After completing and reviewing your code, submit your solution.

</details>


---

# Travel Guide Assistant
In this project, let's build a <b>Travel Guide Assistant</b> using Python that utilizes <b>LangChain</b> to create a conversation with the <b>Google Gemini</b> model that gives brief recommendations for tourist destinations.

### Set Up Instructions
<details>
<summary>Click to view</summary>

* Have API keys and credentials ready for:

  * <a href="https://aistudio.google.com/api-keys" target="_blank" rel="noopener noreferrer">Google Gemini</a>

* Create a `.env` file in your project directory and add your API key:

```
GEMINI_API_KEY="your_api_key_here"
```

<MultiLineNote> Before you begin, refer to the <a href="https://learning-beta.earlywave.in/course?c_id=8874b642-82db-4274-8d71-b9940316db8d&s_id=fcf669b3-f01f-4e2e-ac81-9b5eea57ca20&t_id=dc1a531d-b441-4bf8-ad25-73f29fe35f28" target="_blank">
Cloud IDE Walkthrough </a> to get familiar with the environment.
</MultiLineNote>
</details>

### Completion Instructions
<details>
<summary>Functionality to be implemented</summary>
<br/>

Your code should implement the following functionality:

* Import the required modules from LangChain for chat model initialization and message types.
* Load the Gemini API key from the `.env` file using `load_dotenv()` and `os.getenv()`.
* Create a <b>SystemMessage</b> that sets the model as: `"You are a travel guide who gives brief recommendations for tourist destinations."`
* Create a <b>HumanMessage</b> that asks: `"Suggest top 3 places to visit in Japan."`
* Store both messages in a list.
* Initialize the `google_genai:gemini-2.5-flash` model using `init_chat_model` with the API key.
* Invoke the model with the messages list.
* Print only the text content of the response using `response.content`.
</details>

### Example Usage
<details>
<summary>Click to view</summary>
<br/>

Use the following inputs to test your code:

```
SystemMessage: You are a travel guide who gives brief recommendations for tourist destinations.
```
```
HumanMessage: Suggest top 3 places to visit in Japan.
```
</details>

### Important Note
<details>
<summary>Click to view</summary>
<br>

**The following instructions are required for the tests to pass:**

* You must use `init_chat_model` from `langchain.chat_models` to initialize the model.
* You must use `SystemMessage` and `HumanMessage` from `langchain.messages`.
* The API key <b>must be loaded</b> using `load_dotenv()` and `os.getenv('GEMINI_API_KEY')`.
* The model string must be `"google_genai:gemini-2.5-flash"`.
* You must invoke the model using the `invoke()` method with the messages list.
* The code must print only the textual part of the response using `response.content`.
</details>

### Resources
<details>
<summary>Documentation & Tutorials</summary>

* <a href="https://pypi.org/project/google-genai/" target="_blank">google-genai Documentation</a>
* <a href="https://pypi.org/project/python-dotenv/" target="_blank">python-dotenv Documentation</a>
* <a href="https://python.langchain.com/docs/concepts/messages/" target="_blank">LangChain Documentation</a>
</details>

### Submission Instructions
<details>
<summary>Click to view</summary>

* Check the implementation and run your code using command `python app.py`.
* Verify the output.
* Submit your code using command `ccbp submit GENAI91BHG`.
</details>


---

# PDF Content Previewer

In this project, let's build a **PDF Content Previewer** using **LangChain** to load a PDF document and display a preview of its content.


### Set Up Instructions

<details>
<summary>Click to view</summary>

<MultiLineNote> Before you begin, refer to the <a href="https://learning.ccbp.in/course?c_id=8874b642-82db-4274-8d71-b9940316db8d&s_id=fcf669b3-f01f-4e2e-ac81-9b5eea57ca20&t_id=dc1a531d-b441-4bf8-ad25-73f29fe35f28" target="_blank"><b>Cloud IDE Walkthrough</b></a> to get familiar with the environment.
</MultiLineNote>

</details>


### Completion Instructions

<details>
<summary>Functionality to be implemented</summary>
<br/>

Your code should implement the following functionality:

* Import `PyPDFLoader` from Langchain Document Loaders.
* You will be provided with a PDF file named `attention_all_you_need.pdf` in the prefilled code
* Load the PDF file using PDF loader.
* Store all pages as document objects.
* Print the metadata of the first page
* Print the full content of the first page:

</details>



### Important Note

<details>
<summary>Click to view</summary>
<br>
**The following instructions are required for the tests to pass:**

* Import required libraries.
* Load the PDF using PyPDFLoader.
* Print:

  * Metadata of the first page
  * Content of the first page 

</details>


### Resources

<details>
<summary>Documentation & Tutorials</summary>

* <a href="https://docs.langchain.com/oss/python/integrations/document_loaders" target="_blank">LangChain Document Loaders</a>
* <a href="https://docs.langchain.com/oss/python/integrations/document_loaders/pypdfloader" target="_blank">PyPDF Documentation</a>

</details>


### Submission Instructions

<details>
<summary>Click to view</summary>

* Check the implementation.
* Run your code using `python app.py`.
* Verify the output.
* Submit your code.

</details>


---

# DocuChat with PDF

In this project, let's build a **Docu Chat Application** using **LangChain** to load a research paper, splits it into chunks, stores embeddings in a **Chroma vector database**, and allows us to ask questions about the document using the **AI model**.


### Set Up Instructions

<details>
<summary>Click to view</summary>


* Create a `.env` file in your project directory and add your Google API key:

```
GOOGLE_API_KEY="your_api_key_here"
```

<MultiLineNote> Before you begin, refer to the <a href="https://learning.ccbp.in/course?c_id=8874b642-82db-4274-8d71-b9940316db8d&s_id=fcf669b3-f01f-4e2e-ac81-9b5eea57ca20&t_id=dc1a531d-b441-4bf8-ad25-73f29fe35f28" target="_blank"><b>Cloud IDE Walkthrough</b></a> to get familiar with the environment.
</MultiLineNote>

</details>


### Completion Instructions

<details>
<summary>Functionality to be implemented</summary>
<br/>

Your code should implement the following functionality:

* You will be provided with a PDF file named `Attention_Is_All_You_Need.pdf` in the prefilled code.
* Initialize `HuggingFaceEmbeddings` with the model.
* Create a `Chroma` vector store.
* Add the split documents to the vector store.
* Retrieve a sample embedding using `vector_store.get()` 
* Initialize the chat model.
* Implement the function `retrieve_context(query)` to:

  * Performs similarity search on the vector store
  * Combines the retrieved document metadata and content into a context string

* Implement the function `ask_about_pdf(user_query)` to:

  * Retrieves context using the `retrieve_context` function
  * Creates system and user messages
  * Invokes the model using `model.invoke()`
  * Returns the answer, source documents, and context used


* Print:

  * The full result dictionary
  * The generated answer from the model

</details>


### Important Note

<details>
<summary>Click to view</summary>
<br>

**The following instructions are required for the tests to pass:**

* Import required libraries.
* You must use `HuggingFaceEmbeddings`.
* You must use `Chroma` as the vector database with the specified collection name and persist directory.
* Initialize `Gemini` chat model.
* The code must print:
  * Final result dictionary
  * Generated answer

</details>


### Resources

<details>
<summary>Documentation & Tutorials</summary>

* <a href="https://docs.langchain.com/oss/python/integrations/document_loaders/pypdfloader" target="_blank">PyPDFLoader Documentation</a>
* <a href="https://docs.langchain.com/oss/python/integrations/splitters" target="_blank">LangChain Text Splitters</a>
* <a href="https://docs.langchain.com/oss/python/integrations/vectorstores/chroma" target="_blank">Chroma Vector Store</a>
* <a href="https://docs.langchain.com/oss/python/integrations/text_embedding/huggingfacehub" target="_blank">HuggingFace Embeddings</a>
* System Message

```
You are a helpful chatbot.
Use only the following pieces of context to answer the question. Don't make up any new information:
{context}
```
</details>


### Submission Instructions

<details>
<summary>Click to view</summary>

* Check the implementation.
* Run your code using `python app.py`.
* Verify the output.
* Submit your code .
</details>


---

# TravelBuddy Agent
In this project, let's build a <b>TravelBuddy Agent</b> using <b>LangChain</b> to help users plan their trips by researching destinations and finding available flight options.

### Set Up Instructions

<details>
<summary>Click to view</summary>

* Have API keys and credentials ready for:
  * <a href="https://aistudio.google.com/apikey" target="_blank" >Google Gemini API Key</a>
  * <a href="https://tavily.com/" target="_blank" >Tavily Search API</a>
  * <a href="https://serpapi.com/" target="_blank" >SerpAPI</a>
* Update the API keys in the .env file provided in your project directory

<MultiLineNote> Before you begin, refer to the <a href="https://learning-beta.earlywave.in/course?c_id=8874b642-82db-4274-8d71-b9940316db8d&s_id=fcf669b3-f01f-4e2e-ac81-9b5eea57ca20&t_id=dc1a531d-b441-4bf8-ad25-73f29fe35f28" target="_blank">
Cloud IDE Walkthrough </a> to get familiar with the environment.
</MultiLineNote>

</details>

### Completion Instructions

<details>
<summary>Functionality to be implemented</summary>
<br/>

Your code should implement the following functionality:

- Import the required libraries and load environment variables
- Initialize the chat model with Google Gemini
- Set up <b>Tavily Search</b> as a tool for `destination research`
- Create a <b>custom flight search tool</b> using - <a href="https://serpapi.com/google-flights-api" target="_blank" rel="noopener noreferrer">SerpApi Google Flights API</a> 
- Define a <b>system prompt</b> that guides the agent's behavior
- Create the agent with the model and tools, invoke it with a user query, and print the response

</details>

### Important Note

<details>
<summary>Click to view</summary>
<br>

**The following instructions are required for the tests to pass:**

- Import the required libraries and load the environment variables
- Initialize the model with `"google_genai:gemini-2.5-flash"`
- Configure `TavilySearch` with `max_results=5` and `search_depth="advanced"`
- Make the flight search function a LangChain tool that accepts `origin`, `destination`, and `date` parameters
- Use SerpAPI's Google Flights engine with `currency="INR"` and `type="2"
- Use `create_agent()` with model, tools, and system_prompt as parameters
- Invoke the agent with the user query

</details>

### Resources

<details>
<summary>Documentation & Tutorials</summary>

* <a href="https://pypi.org/project/python-dotenv/" target="_blank">python-dotenv Documentation</a>
* <a href="https://python.langchain.com/docs/how_to/custom_tools/" target="_blank">LangChain Custom Tools Documentation</a>
* <a href="https://python.langchain.com/docs/concepts/agents/" target="_blank">LangChain Agents Documentation</a>
* <a href="https://docs.tavily.com/" target="_blank">Tavily Search Documentation</a>
* <a href="https://serpapi.com/google-flights-api" target="_blank">SerpAPI Google Flights Documentation</a>
* <a href="https://python.langchain.com/docs/integrations/chat/google_generative_ai/" target="_blank">LangChain Google GenAI Integration</a>

</details>

<details>
<summary>Prompts to be used</summary>
<br>

**System Prompt:** (Use this to define the agent's behavior)

```
You are a TravelBuddy assistant that helps travelers plan trips.
You have access to these tools:
- destination_research_tool: Research attractions, culture, and travel tips
- search_flights: Find flight options (use IATA codes: HYD=Hyderabad, GOI=Goa, BOM=Mumbai, DEL=Delhi, BLR=Bangalore)
Help the traveler by researching destinations and finding flights.
Present results in a clean, readable format with clear sections.
Don't use markdown format.
```

**Tool Docstring for search_flights:**

```
Search for flights using SerpAPI Google Flights. Date should be in YYYY-MM-DD format like '2026-12-15'.
```

**User Query:**

```
I want to visit Goa from Hyderabad on 2026-12-15. Show me top attractions and flight options
```

</details>

### Submission Instructions

<details>
<summary>Click to view</summary>

* Check the implementation and run your code using command `python app.py`.
* Verify that the output displays destination information including attractions and culture, followed by a list of available flights with details like airline, flight number, departure/arrival times, duration, stops, and price.

</details>


---

# TravelBuddy Agent with Memory

In this project, let's build a <b>TravelBuddy Agent with Memory</b> using <b>LangChain</b> and <b>LangGraph</b> to help users plan trips by researching destinations and finding flight options with <b>conversational memory</b>.

### Set Up Instructions

<details>
<summary>Click to view</summary>

* Have API keys and credentials ready for:
  * <a href="https://aistudio.google.com/app/apikey" target="_blank" rel="noopener noreferrer">Google AI Studio (Gemini API)</a>
  * <a href="https://app.tavily.com/home" target="_blank" rel="noopener noreferrer">Tavily Search API</a>
  * <a href="https://serpapi.com/manage-api-key" target="_blank" rel="noopener noreferrer">SerpAPI</a>

* Update the API keys in the .env file provided in your project directory

<MultiLineNote> Before you begin, refer to the <a href="https://learning-beta.earlywave.in/course?c_id=8874b642-82db-4274-8d71-b9940316db8d&s_id=fcf669b3-f01f-4e2e-ac81-9b5eea57ca20&t_id=dc1a531d-b441-4bf8-ad25-73f29fe35f28" target="_blank">
Cloud IDE Walkthrough </a> to get familiar with the environment.
</MultiLineNote>

</details>

### Completion Instructions

<details>
<summary>Functionality to be implemented</summary>
<br/>

Your code should implement the following functionality:

- Import the required memory checkpointer class from <b>LangGraph</b>
- Add <b>memory capabilities</b> to the agent by creating a checkpointer instance
- Create a configuration dictionary with a configurable thread identifier
- Update the agent creation to include the memory checkpointer
- Pass the configuration when invoking the agent for the first query
- Implement a <b>follow-up query</b> that demonstrates memory by referencing previous conversation context
- Invoke the agent again with the follow-up query using the same configuration to maintain conversation history

</details>

### Important Note

<details>
<summary>Click to view</summary>
<br>

**The following instructions are required for the tests to pass:**

- Import the required memory checkpointer class from <b>LangGraph</b>
- Create a checkpointer instance using `InMemorySaver()`
- A configuration dictionary must be created with a configurable thread identifier
- Pass the `checkpointer` parameter when calling `create_agent()`
- Implement a follow-up query that demonstrates memory by referencing previous conversation context
- Include the `config` parameter when invoking the agent for both queries


</details>

### Resources

<details>
<summary>Documentation & Tutorials</summary>

* <a href="https://langchain-ai.github.io/langgraph/concepts/persistence/" target="_blank">LangGraph Memory and Persistence</a>
* <a href="https://python.langchain.com/docs/how_to/migrate_agent/" target="_blank">LangChain Agents Documentation</a>
* <a href="https://serpapi.com/google-flights-api" target="_blank">SerpAPI Google Flights Documentation</a>

</details>

<details>
<summary>Prompts to be used</summary>
<br>

**First User Query:** (Initial travel planning request)

```
I want to visit Goa from Hyderabad on 2026-12-15. Show me top attractions and flight options
```

**Follow-up Query:** (Tests memory by referencing previous conversation)

```
Tell me more about the first flight you found
```

</details>

### Submission Instructions

<details>
<summary>Click to view</summary>

* Check the implementation and run your code using command `python app.py`.
* Verify that the output contains responses to both queries, with the second response demonstrating memory by providing details about a specific flight from the first query without needing to repeat the search.

</details>


---

# Medical Guidelines Assistant

In this project, let's build a **Medical Guidelines Assistant** using **LangChain** that can answer questions from World Health Organization (WHO) guidelines and fetch current medical information from the web.

### Set Up Instructions

<details>
<summary>Click to view</summary>

* Have API keys and credentials ready for:
  * <a href="https://aistudio.google.com/app/apikey" target="_blank" rel="noopener noreferrer">Google Gemini API Key</a>
  * <a href="https://app.tavily.com/home" target="_blank" rel="noopener noreferrer">Tavily API Key</a>

* Update the API keys in the `.env` file provided in your project directory


<MultiLineNote> Before you begin, refer to the <a href="https://learning-beta.earlywave.in/course?c_id=8874b642-82db-4274-8d71-b9940316db8d&s_id=fcf669b3-f01f-4e2e-ac81-9b5eea57ca20&t_id=dc1a531d-b441-4bf8-ad25-73f29fe35f28" target="_blank">Cloud IDE Walkthrough</a> to get familiar with the environment.
</MultiLineNote>

</details>

### Completion Instructions

<details>
<summary>Functionality to be implemented</summary>
<br/>

Your code should implement the following functionality:

- You will be provided with a PDF file named `who_hypertension_guidelines.pdf` in the prefilled code.
- Import the required libraries and load environment variables
- Convert the `retrieve_from_guidelines` function into a **LangChain tool**
- Implement the function body to perform **similarity search** on the vector store and return formatted results
- Set up **Tavily Search** as a web search tool for fetching current medical information
- Define a **system prompt** that guides the agent to choose between the guidelines tool and web search
- **Create the agent** with the model and tools, invoke it with a user query, and print the response

</details>

### Important Note

<details>
<summary>Click to view</summary>
<br>

**The following instructions are required for the tests to pass:**

- Import the required libraries and load required API Keys from the environment variables
- Convert `retrieve_from_guidelines` into a LangChain tool and add a meaningful docstring
- Set up **Tavily Search** as the web search tool with the required configuration parameters
- Define a system prompt that instructs the agent when to use each tool
- Create the agent by passing the model, tools, and system prompt
- Invoke the agent with the user query and print the final response

</details>

### Resources

<details>
<summary>Documentation & Tutorials</summary>

- <a href="https://python.langchain.com/docs/how_to/custom_tools/" target="_blank" rel="noopener noreferrer">LangChain Custom Tools Documentation</a>
- <a href="https://python.langchain.com/docs/concepts/agents/" target="_blank" rel="noopener noreferrer">LangChain Agents Documentation</a>
- <a href="https://docs.tavily.com/" target="_blank" rel="noopener noreferrer">Tavily Search Documentation</a>
- <a href="https://python.langchain.com/docs/integrations/vectorstores/chroma/" target="_blank" rel="noopener noreferrer">LangChain Chroma Vector Store Documentation</a>
- <a href="https://nkb-backend-ccbp-media-static.s3-ap-south-1.amazonaws.com/ccbp_beta/media/content_loading/uploads/370b72d7-e7aa-4cfe-8d3e-8f3a3f24c143_who_hypertension_guidelines.pdf" target="_blank" rel="noopener noreferrer">Who Hypertension Guidelines.pdf</a>

</details>

<details>
<summary>Prompts and Queries to be used</summary>
<br>

**Tool Docstring for `retrieve_from_guidelines`:**

```
Retrieve information from the WHO Hypertension Guidelines PDF.
```

**System Prompt:**

```
You are a medical education assistant with access to two tools:
1. retrieve_from_guidelines: Use this to find information from the
   WHO Hypertension Guidelines PDF
2. TavilySearch: Use this to find current information
   not in the guidelines (recent approvals, updated trials, etc.)

Strategy:
- For drug dosages, thresholds, contraindications, diagnostic criteria → use retrieve_from_guidelines
- For recent drug approvals, updated evidence, guideline revisions → use TavilySearch
- For comparing guideline recommendations vs new research → use both tools
```

**User Query:**

```
What medicine does the WHO guideline recommend for high blood pressure, and what are the latest treatment options available?
```

</details>

### Submission Instructions

<details>
<summary>Click to view</summary>

- Check the implementation and run your code using the command `python app.py`
- Verify that the output displays the agent's response to the user query

</details>


---

# Email Inbox Summarizer Agent using MCP

In this project, let's build an <b>Email Inbox Summarizer Agent</b> using <b>LangChain</b> and <b>MCP (Model Context Protocol)</b> to help users efficiently manage their Gmail inbox by automatically summarizing unread emails, categorizing them by priority, and drafting appropriate responses.

### Set Up Instructions

<details>
<summary>Click to view</summary>

* Have API keys and credentials ready for:
  * <a href="https://app.composio.dev/" target="_blank" rel="noopener noreferrer">Composio</a>
  * <a href="https://aistudio.google.com/app/api-keys" target="_blank" rel="noopener noreferrer">Google Gemini API Key</a>

* Update the API keys in the .env file provided in your project directory

<MultiLineNote> Before you begin, refer to the <a href="https://learning-beta.earlywave.in/course?c_id=8874b642-82db-4274-8d71-b9940316db8d&s_id=fcf669b3-f01f-4e2e-ac81-9b5eea57ca20&t_id=dc1a531d-b441-4bf8-ad25-73f29fe35f28" target="_blank">
Cloud IDE Walkthrough </a> to get familiar with the environment.
</MultiLineNote>

</details>

### Completion Instructions

<details>
<summary>Functionality to be implemented</summary>
<br/>

Your code should implement the following functionality:

- Import the required libraries and Load environment variables to access API keys
- Define a comprehensive <b>system prompt</b> for the email management agent
- create a config with Dedicated Server and All Tools, connecting a Google account via OAuth, and copying the HTTP endpoint URL
- Configure the <b>MultiServerMCPClient</b> with <b>Gmail MCP server</b> connection
- Create an async function to run the inbox summarizer agent
- Get MCP tools and create the agent with model, tools, and system prompt
- Invoke the agent with a user query for inbox management
- Run the async function using `asyncio.run()`

<MultiLineNote>

- **Google Colab** has an async event loop running by default, so `await function_name()` works directly in notebook cells.

- **IDEs** like VS Code and PyCharm do not have a default event loop. `asyncio.run(function_name())` is used to start one and execute the async function.
    - Import asyncio at the top: `import asyncio`
    - Replace `await function_name()` with `asyncio.run(function_name())`

- Both approaches do the same thing — run the async function and wait for it to complete.
</MultiLineNote>


</details>

### Important Note

<details>
<summary>Click to view</summary>
<br>

**The following instructions are required for the tests to pass:**

- Import the required libraries and `asyncio` modules and Load environment variables to access API keys
- Configure MultiServerMCPClient with `mcp_gmail` server using transport `"http"` and the provided Composio URL
- Include the `x-api-key` header with the Composio API key in the client configuration
- Create an async function that gets MCP tools using `await client.get_tools()`
- Use `create_agent()` with model, MCP tools, system prompt
- Invoke the agent asynchronously using `await agent.ainvoke()` with proper message format
- Print the response content from the last message
- Execute the async function using `asyncio.run()`

</details>

### Resources

<details>
<summary>Documentation & Tutorials</summary>

* <a href="https://python.langchain.com/docs/integrations/tools/" target="_blank">LangChain Tools Documentation</a>
* <a href="https://docs.composio.dev/" target="_blank">Composio MCP Documentation</a>
* <a href="https://docs.python.org/3/library/asyncio.html" target="_blank">Python Asyncio Documentation</a>

</details>

<details>
<summary>Prompts to be used</summary>
<br>

**System Prompt:** (Define the agent's role and workflow for email management)

```
You are an Email Inbox Summarizer & Draft Responder that helps users manage their Gmail inbox efficiently.
You have access to these Gmail tools:
- GMAIL_FETCH_EMAILS: Fetch emails from inbox (supports filters like unread, from, subject keywords)
- GMAIL_CREATE_DRAFT: Create a draft reply or new email
- GMAIL_MODIFY_LABELS: Add labels like "Urgent", "Follow Up" to emails
- GMAIL_LIST_LABELS: List all available labels in the account
- GMAIL_REPLY_TO_THREAD: Reply within an existing email thread
Your workflow:
1. First use GMAIL_FETCH_EMAILS to get the latest unread emails
2. Summarize each email in 1-2 lines
3. Categorize them into: URGENT, NEEDS REPLY, FYI/INFORMATIONAL
4. For emails that need a reply, use GMAIL_CREATE_DRAFT to draft a professional response
5. Optionally use GMAIL_MODIFY_LABELS to tag important emails
Present your summary in this format:
INBOX SUMMARY (X unread emails found)
URGENT
- [Sender] Subject — 1-line summary
  Draft reply: Created / Not needed
NEEDS REPLY
- [Sender] Subject — 1-line summary
  Draft reply: Created
FYI / INFORMATIONAL
- [Sender] Subject — 1-line summary
DRAFTS CREATED
- List of draft replies created with a preview of what was written
Don't use markdown format. Use plain text with clear sections and proper spacing.
```

**User Query:** (Request for inbox management and email processing)

```
Check my inbox, summarize all unread emails, and draft replies for any that look important or need a response.
```

</details>

### Submission Instructions

<details>
<summary>Click to view</summary>

* Check the implementation and run your code using command `python app.py`.
* Verify that the output contains an inbox summary with categorized emails and information about any draft replies created.

</details>


---


# Game Development Crew

In this project, let's build a <b>Game Development Crew</b> using <b>CrewAI</b> to automatically design, code, and review a playable 2D game — by creating a team of 3 specialized AI agents that collaborate sequentially to turn a one-line game idea into a complete Pygame prototype.

### Set Up Instructions

<details>
<summary>Click to view</summary>

* Have API keys and credentials ready for:
  * <a href="https://aistudio.google.com/app/api-keys" target="_blank" rel="noopener noreferrer">Google Gemini API Key</a>
  * <a href="https://serper.dev/" target="_blank" rel="noopener noreferrer">Serper API Key</a>

* Update the API keys in the .env file provided in your project directory

<MultiLineNote> Before you begin, refer to the <a href="https://learning-beta.earlywave.in/course?c_id=8874b642-82db-4274-8d71-b9940316db8d&s_id=fcf669b3-f01f-4e2e-ac81-9b5eea57ca20&t_id=dc1a531d-b441-4bf8-ad25-73f29fe35f28" target="_blank">
Cloud IDE Walkthrough </a> to get familiar with the environment.
</MultiLineNote>

</details>

### Completion Instructions

<details>
<summary>Functionality to be implemented</summary>
<br/>

Your code should implement the following functionality:

- Import the required libraries from CrewAI and CrewAI Tools
- Initialize the <b>SerperDevTool</b> for web search capability
- Create a <b>Creative Game Designer</b> agent that designs game concepts and mechanics from the user's idea
- Create a <b>Senior Python Game Developer</b> agent that writes complete Pygame code based on the design
- Create a <b>QA Engineer & Code Reviewer</b> agent that reviews, tests, and improves the final code
- Define a task for each agent with a clear description and expected output
- Use the <b>context</b> parameter to pass output from previous tasks to the next task
- Assemble the <b>Crew</b> with all three agents and tasks in sequential process
- Execute the crew using <b>kickoff()</b> with the game idea as input

</details>

### Important Note

<details>
<summary>Click to view</summary>
<br>

**The following instructions are required for the tests to pass:**

- Import required libraries from `crewai` and `crewai_tools`
- Create three agents: `game_designer`, `senior_engineer`, `qa_engineer` — each with <b>role</b>, <b>goal</b>, <b>backstory</b>, <b>verbose=True</b>, and <b>llm</b>
- The Senior Python Game Developer agent should have the SerperDevTool provided via the <b>tools</b> parameter
- Create three tasks: `task_design`, `task_code`, `task_review` — each with <b>description</b>, <b>expected_output</b>, and <b>agent</b>
- Assemble the Crew by passing all three agents in order, all three tasks in order, and using sequential process
- Use the <b>kickoff</b> method with the game idea passed as an input variable
- Print the result

</details>

### Resources

<details>
<summary>Documentation & Tutorials</summary>

* <a href="https://docs.crewai.com/en/concepts/agents" target="_blank">CrewAI Agents Documentation</a>
* <a href="https://docs.crewai.com/en/concepts/tasks" target="_blank">CrewAI Tasks Documentation</a>
* <a href="https://docs.crewai.com/en/concepts/crews" target="_blank">CrewAI Crews Documentation</a>
* <a href="https://docs.crewai.com/en/concepts/tools" target="_blank">CrewAI Tools Documentation</a>

</details>

<details>
<summary>Prompts to be used</summary>
<br>

**Creative Game Designer Agent:**

```
role="Creative Game Designer"
goal="Come up with fun, feasible game concepts and detailed mechanics based on user idea"
backstory=
  "You are an experienced game designer."
  "You excel at turning vague ideas into clear, exciting game designs including:"
  "- core loop, rules, win/lose conditions"
  "- basic entities (player, enemies, items)"
  "- controls and feel"
  "Keep it simple enough to implement in pure Python + Pygame in one file."
```

**Senior Python Game Developer Agent:**

```
role="Senior Python Game Developer"
goal="Write clean, working Python code (using Pygame) for the described game"
backstory=
  "You are a senior software engineer specialized in Python game development with Pygame."
  "You write structured, readable code with:"
  "- Proper game loop, event handling, drawing"
  "- Comments explaining key parts"
  "- Error handling where needed"
  "You always produce a complete, runnable .py file."
```

**QA Engineer & Code Reviewer Agent:**

```
role="QA Engineer & Code Reviewer"
goal="Test, review, and improve the code for bugs, playability, and completeness"
backstory=
  "You are a meticulous QA engineer and code reviewer."
  "You carefully check:"
  "- Does the code run without errors?"
  "- Does it implement ALL the designed features?"
  "- Is it fun/playable? Any obvious balance issues?"
  "- Code style, variable names, comments"
  "Suggest fixes or small improvements and output the FINAL improved code."
```

**Task - Design (for Creative Game Designer):**

```
description=
  "Take the user's game idea: {game_idea}"
  "1. Clarify and expand it into a fun, simple 2D game"
  "2. Describe: objective, controls, entities, win/lose"
  "3. Keep scope small (one level, basic mechanics)"
  "Output format:"
  "## Game Design Document"
  "- Title: ..."
  "- Genre: ..."
  "- Objective: ..."
  "- Controls: ..."
  "- Entities: ..."
  "- Mechanics: ..."
expected_output="A clear markdown Game Design Document"
```

**Task - Code (for Senior Python Game Developer):**

```
description=
  "Using the game design from the previous task"
  "Write a COMPLETE, standalone Python script using Pygame that implements the game."
  "- Include import pygame, sys, random (if needed)"
  "- Full game loop, init, events, update, draw"
  "- Make it runnable with python game.py"
  "- Add simple comments"
  "- The main game loop must be exposed in the python code, it should not be inside any function like main"
  "- Final answer MUST be ONLY the Python code and Instructions on how to play the game"
expected_output="A complete runnable Pygame Python script"
```

**Task - Review (for QA Engineer & Code Reviewer):**

```
description=
  "Review the Python code from the previous task."
  "1. Check for syntax/runtime errors"
  "2. Verify it matches the design document"
  "3. Test mentally: does it have init, loop, quit handling, drawing?"
  "4. Suggest fixes/improvements if needed"
  "5. Output the FINAL, improved, ready-to-run code"
  "Your final answer MUST be ONLY the complete Python code along with the instructions on how to play the game"
expected_output="Final polished, runnable Pygame Python script and instructions on how to play the game"
```

**Game Idea Input:** (Sample game idea to build)

```
"A fun endless runner where a character jumps over obstacles"
```

</details>

### Submission Instructions

<details>
<summary>Click to view</summary>

* Check the implementation and run your code using command `python app.py`.
* Verify that the output shows a Game Design Document with title, genre, and mechanics, followed by a complete runnable Pygame Python script, and a final reviewed version with improvements and instructions on how to play the game.

</details>


---

# Study Assistant

In this project, let's <b>Evaluate the Study Assistant</b> by measuring the quality of its AI-generated responses using <b>BLEU</b> and <b>BERTScore</b> to help users assess and measure the quality of AI-generated educational content using standardized scoring methods.

### Set Up Instructions

<details>
<summary>Click to view</summary>

* Have API keys and credentials ready for:
  * <a href="https://aistudio.google.com/app/apikey" target="_blank" rel="noopener noreferrer">Google Gemini API Key</a>

* Update the API keys in the .env file provided in your project directory

<MultiLineNote> Before you begin, refer to the <a href="https://learning-beta.earlywave.in/course?c_id=8874b642-82db-4274-8d71-b9940316db8d&s_id=fcf669b3-f01f-4e2e-ac81-9b5eea57ca20&t_id=dc1a531d-b441-4bf8-ad25-73f29fe35f28" target="_blank">
Cloud IDE Walkthrough </a> to get familiar with the environment.
</MultiLineNote>

</details>

### Completion Instructions

<details>
<summary>Functionality to be implemented</summary>
<br/>

Your code should implement the following functionality:

- Import the <b>evaluate library</b> for implementing evaluation metrics
- Create test data with questions and reference answers for evaluation
- Build an evaluation function that generates predictions using the study assistant
- Implement <b>BLEU scoring</b> to measure text similarity against reference answers
- Implement <b>BERTScore</b> to measure semantic similarity using transformer models
- Execute the evaluation with the "Friendly" persona and display the results

</details>

### Important Note

<details>
<summary>Click to view</summary>
<br>

**The following instructions are required for the tests to pass:**

- Import `evaluate` library for accessing evaluation metrics
- Create a `test_data` list containing dictionaries with `"question"` and `"reference"` keys
- Implement `evaluate_study_assistant()` function that takes `test_data` and `persona` parameters
- Use `evaluate.load("bleu")` and compute with `max_order=2` parameter
- Use `evaluate.load("bertscore")` and compute with `lang='en'` parameter
- Call the evaluation function with `test_data` and `"Friendly"` persona

</details>

### Resources

<details>
<summary>Documentation & Tutorials</summary>

* <a href="https://github.com/huggingface/evaluation-guidebook" target="_blank">Evaluation Documentation</a>
* <a href="https://www.ibm.com/docs/en/watsonx/saas?topic=metrics-bleu" target="_blank">BLEU Metric Documentation</a>
* <a href="https://bertscore.com/" target="_blank">BERTScore Metric Documentation</a>

</details>

<details>
<summary>Prompts to be used</summary>
<br>

**Test Data:** (Use these questions and reference answers in your test data)

| Question | Reference Answer |
|----------|-----------------|
| What is a variable in programming? | A variable is a container that stores data values. It has a name and can hold different types of data like numbers or text. |
| What are LLMs? | LLMs or Large Language Models are AI systems trained on massive amounts of text data. They can understand and generate human-like text. |
| What is a loop in programming? | A loop is a programming construct that repeats a block of code multiple times until a condition is met. |

</details>

### Submission Instructions

<details>
<summary>Click to view</summary>

* Check the implementation and run your code using command `python app.py`.
* Verify that the output displays BLEU Score and BERTScore F1 metrics with three decimal precision for the Friendly persona evaluation.

</details>


---

# Science Buddy Assistant

In this project, let's <b>Evaluate the Science Buddy Assistant</b> by measuring the quality of its AI-generated science explanations using <b>LLM-as-a-Judge</b> and <b>DeepEval G-Eval metrics</b> to help users assess and measure the quality of AI-generated educational content for kids using custom evaluation criteria.

### Set Up Instructions

<details>
<summary>Click to view</summary>

* Have API keys and credentials ready for:
  * <a href="https://aistudio.google.com/app/apikey" target="_blank" rel="noopener noreferrer">Google Gemini API Key</a>

* Update the API keys in the .env file provided in your project directory

<MultiLineNote> Before you begin, refer to the <a href="https://learning-beta.earlywave.in/course?c_id=8874b642-82db-4274-8d71-b9940316db8d&s_id=fcf669b3-f01f-4e2e-ac81-9b5eea57ca20&t_id=dc1a531d-b441-4bf8-ad25-73f29fe35f28" target="_blank">
Cloud IDE Walkthrough </a> to get familiar with the environment.
</MultiLineNote>

</details>

### Completion Instructions

<details>
<summary>Functionality to be implemented</summary>
<br/>

The prefilled code already includes the Science Explainer application with two personality prompts ("Friendly" and "Academic"), the `science_explainer()` function, and response generation. 

Your code should implement the following functionality:

- Import the required libraries for <b>DeepEval</b> evaluation framework
- Implement <b>LLM-as-a-Judge</b> manual evaluation with a system prompt and define the `evaluate_response(question, persona, response)` function
- Set up the <b>DeepEval</b> evaluation framework where you configure the Judge LLM, define built-in and custom metrics, create test cases, and run the evaluation
- Configure <b>GeminiModel</b> as the Judge LLM for DeepEval
- Define a built-in <b>AnswerRelevancyMetric</b> for relevance scoring
- Create a <b>LLMTestCase</b> with the question and explainer response
- Define custom <b>G-Eval metrics</b> for Accuracy, Clarity, Use of Analogies, Follow-up Question, and Persona Consistency
- Run all metrics together using DeepEval's `evaluate()` function and display results

</details>

### Important Note

<details>
<summary>Click to view</summary>
<br>

**The following instructions are required for the tests to pass:**

- Import the required libraries for <b>DeepEval</b> evaluation framework including AnswerRelevancyMetric, GEval, GeminiModel, LLMTestCase, LLMTestCaseParams, and evaluate
- Create the LLM-as-a-Judge evaluation prompt and define `evaluate_response` function that takes question, persona, and response as parameters
- Set up the DeepEval evaluation framework where you configure the Judge LLM, define built-in and custom metrics, create test cases, and run the evaluation
- Configure the Judge LLM using GeminiModel with the model name and API key
- Define the built-in relevance metric using AnswerRelevancyMetric with a threshold of 0.7 and include_reason enabled
- Create a test case using LLMTestCase with the input question and actual output from the explainer
- Define custom G-Eval metrics for `accuracy_metric`, `clarity_metric` , `analogy_metric`, `followup_metric`, and `persona_metric` each with a threshold of 0.7 and evaluation params for INPUT and ACTUAL_OUTPUT
- Run the evaluation using the evaluate function with the test case and at least one metric

</details>

### Resources

<details>
<summary>Documentation & Tutorials</summary>

* <a href="https://ai.google.dev/gemini-api/docs" target="_blank">Google Gemini API Documentation</a>
* <a href="https://deepeval.com/docs/getting-started" target="_blank">DeepEval Documentation</a>
* <a href="https://deepeval.com/docs/metrics-llm-evals" target="_blank">G-Eval Custom Metrics Guide</a>

</details>

<details>
<summary>Prompts to be used</summary>
<br>

**Manual Evaluation Prompt:** (Use this for the LLM-as-a-Judge evaluation)

```
You are an expert evaluator for AI science explainers designed for kids aged 8-12.

Evaluate the Science Explainer's response based on these 6 criteria.
Score each from 1-5 (5 = excellent, 3 = acceptable, 1 = poor).

## Evaluation Criteria:

1. **Accuracy** (1-5): Is the scientific information factually correct?
  - 5: Completely accurate, no errors
  - 3: Mostly accurate, minor issues
  - 1: Contains factual errors

2. **Clarity** (1-5): Is it easy for a kid aged 8-12 to understand?
  - 5: Crystal clear, perfect for young learners
  - 3: Understandable but could be simpler
  - 1: Too complex, uses unexplained scientific jargon

3. **Relevance** (1-5): Does it directly answer the question asked?
  - 5: Perfectly on-topic
  - 3: Mostly relevant with some tangents
  - 1: Goes off-topic or misses the point

4. **Use of Analogies** (1-5): Does it use kid-friendly examples or analogies?
  - 5: Excellent analogies using toys, food, games, or everyday things kids know
  - 3: Has some examples but could be more relatable for kids
  - 1: No analogies or examples used

5. **Follow-up Question** (1-5): Does it include a question to spark curiosity?
  - 5: Thoughtful follow-up question that makes kids want to explore more
  - 3: Has a question but it's generic
  - 1: No follow-up question

6. **Persona Consistency** (1-5): Does the tone match the expected persona?
  - For "Friendly": Should be fun, curious, encouraging, uses simple words
  - For "Academic": Should be structured, thorough, defines scientific terms simply
  - 5: Perfect match | 3: Somewhat matches | 1: Wrong tone

## Input Details:

**Kid's Question:** {question}
**Expected Persona:** {persona}
**Explainer Response:** {response}

## Your Evaluation:

Provide your assessment in this exact format:

ACCURACY: [score]/5 - [one line reason]
CLARITY: [score]/5 - [one line reason]
RELEVANCE: [score]/5 - [one line reason]
ANALOGIES: [score]/5 - [one line reason]
FOLLOW_UP: [score]/5 - [one line reason]
PERSONA: [score]/5 - [one line reason]
```

**Accuracy G-Eval Criteria:**

```
Determine if the response contains factually correct scientific information.
The explanation should be accurate and free from errors.
Kids should not learn incorrect science concepts.
```

**Clarity G-Eval Criteria:**

```
Determine if the response is easy for a kid aged 8-12 to understand.
It should avoid unexplained scientific jargon and use simple, age-appropriate language.
A child with no science background should be able to follow the explanation.
```

**Use of Analogies G-Eval Criteria:**

```
Determine if the response uses kid-friendly real-world analogies or examples to explain the science concept.
Good analogies relate complex scientific ideas to everyday things kids know like toys, food, games, and school activities.
```

**Follow-up Question G-Eval Criteria:**

```
Determine if the response includes a meaningful follow-up question that sparks
the kid's curiosity and makes them want to explore the science topic further.
```

**Persona Consistency G-Eval Criteria:**

```
Determine if the response tone matches the expected persona.
For 'Friendly': Should be fun, curious, super encouraging, uses simple words and exciting language.
For 'Academic': Should be structured, thorough, defines scientific terms simply, age-appropriate but educational.
The persona expected is: {personality}
```

</details>

### Submission Instructions

<details>
<summary>Click to view</summary>

* Check the implementation and run your code using command `python app.py`.
* Verify that the output contains the science explainer response, manual LLM-as-a-Judge evaluation scores, and DeepEval framework results with metric assessments.

</details>


---

