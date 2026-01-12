# Owl RAG Crawler

Owl is a production-grade, frontend-driven web crawler built for Retrieval-Augmented Generation (RAG) pipelines. It enables interactive and incremental ingestion of web content, producing embedding-ready output for AI assistants and enterprise knowledge systems.

<img width="1918" height="1022" alt="image" src="https://github.com/user-attachments/assets/9339d4ea-c531-4c08-8607-20c93561d9fc" />

---
## Executive Summary
Owl offers a manageable ingestion pipeline for RAG systems. It provides frontend-driven crawling, respects robots.txt for safety and ensures deduplicated content storage. It uses MongoDB for metadata and FAISS for vector similarity search, forming a reliable backbone for AI data ingestion.

---

## System Architecture



### High-Level Flow
1. **Frontend Ingestion Page**: User input for URLs and parameters.
2. **Ingestion API (FastAPI)**: Manages crawl jobs and state.
3. **Crawl Job Manager**: Orchestrates the crawling process.
4. **Fetcher & Parser**: Asynchronously retrieves pages and cleans HTML.
5. **Cleaner & Chunker**: Splits text into semantic chunks.
6. **Embedding Service**: Generates vectors via OpenRouter (Gemini).
7. **Vector Store (FAISS)**: Stores embeddings for similarity search.
8. **Database (MongoDB)**: Stores page metadata and text chunks.

---

## Features
* **Interactive Crawl Jobs**: Start and stop jobs via UI or API.
* **Scope Control**: Crawl single pages, subpaths or entire domains.
* **Configurable Depth**: Control how deep the crawler navigates.
* **Deduplication**: Content hashing prevents redundant data storage.
* **Vector Search**: Search crawled content using built-in similarity search.
* **Real-time Monitoring**: Track job statistics through the dashboard.

---

## Tech Stack

**Backend**
* Python 3.11+
* FastAPI
* Motor (Async MongoDB)
* FAISS (Vector index)
* BeautifulSoup (Parsing)

**Frontend**
* React 18
* Tailwind CSS
* Axios
* Lucide Icons

---

## Setup & Installation

**1. Clone the repository**
```bash
git clone https://github.com/your-org/owl-rag-crawler.git
cd owl-rag-crawler
```
**2. Backend Setup**
```bash
pip install -r requirements.txt
```
**3. Configure Environment (.env) Create a .env file in the root directory:**
```env
MONGO_URL="mongodb://localhost:27017"
DB_NAME="Rag_Crawler"
CORS_ORIGINS="*"
OPENROUTER_API_KEY="your_api_key"
```
**4. Frontend Setup**
```bash
cd frontend
npm install
```
---
## Usage

**1. Start the Backend**
```bash
uvicorn backend.server:app --reload
```
**2. Start the Frontend**
```bash
cd frontend
npm start
```
**3. Access the Application**
```bash
Open http://localhost:3000 in your browser.
Steps:
- Enter a target URL and configure crawl depth.
- Monitor progress in the dashboard.
- Test results in the Search section.
```
---
## API Endpoints
| Method | Endpoint               | Description                   |
|:------:|:----------------------:|:-----------------------------:|
| POST   | /api/crawl/start       | Start a new crawl job         |
| GET    | /api/crawl/status/{id} | Get real-time job metrics     |
| POST   | /api/crawl/stop/{id}   | Terminate an active job       |
| POST   | /api/search            | Query the vector database     |
