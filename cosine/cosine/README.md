# Enterprise Supermarket Information Retrieval System

A comprehensive document search and retrieval system for enterprise supermarket operations with 4000 realistic documents.

## 🌟 Features

- **4000 Realistic Documents**: Comprehensive dataset covering 12 categories of supermarket operations
- **Advanced Search**: TF-IDF based semantic search with relevance scoring
- **Multi-Filter System**: Filter by category, department, store, region, and date range
- **Clickable Document Links**: Direct access to full documents
- **Professional UI**: Clean, modern interface built with Streamlit
- **500+ Words Per Document**: Detailed, realistic content for each document

## 📁 Project Structure

```
supermarket_ir/
│
├── app.py                                      # Main Streamlit application
├── dataset_generator.py                        # Script to generate 4000 documents
├── enterprise_supermarket_4000_docs.csv        # Generated dataset (after running generator)
├── requirements.txt                            # Python dependencies
└── README.md                                   # This file
```

## 🚀 Setup Instructions for VS Code

### Step 1: Prerequisites

1. **Install Python 3.8+**
   - Download from: https://www.python.org/downloads/
   - During installation, check "Add Python to PATH"

2. **Install VS Code**
   - Download from: https://code.visualstudio.com/

3. **Install Python Extension for VS Code**
   - Open VS Code
   - Go to Extensions (Ctrl+Shift+X)
   - Search for "Python" by Microsoft
   - Click Install

### Step 2: Create Project Directory

1. Open VS Code
2. Create a new folder called `supermarket_ir`
3. Open this folder in VS Code: File → Open Folder → Select `supermarket_ir`

### Step 3: Copy Files

Copy all the following files into your `supermarket_ir` folder:
- `app.py`
- `dataset_generator.py`
- `requirements.txt`
- `README.md`

### Step 4: Create Virtual Environment

1. Open Terminal in VS Code (Terminal → New Terminal or Ctrl+`)

2. Create virtual environment:
   ```bash
   python -m venv venv
   ```

3. Activate virtual environment:
   
   **Windows:**
   ```bash
   venv\Scripts\activate
   ```
   
   **Mac/Linux:**
   ```bash
   source venv/bin/activate
   ```

   You should see `(venv)` at the start of your terminal prompt

### Step 5: Install Dependencies

With virtual environment activated:

```bash
pip install -r requirements.txt
```

This will install:
- streamlit
- pandas
- numpy
- scikit-learn

### Step 6: Generate Dataset

**IMPORTANT**: Run this ONCE to create the dataset:

```bash
python dataset_generator.py
```

This will:
- Generate 4000 realistic supermarket documents
- Create `enterprise_supermarket_4000_docs.csv`
- Take approximately 2-3 minutes to complete

**Output:**
```
==============================================================
ENTERPRISE SUPERMARKET DOCUMENT DATASET GENERATOR
==============================================================
Starting dataset generation...
Generated 500 documents...
Generated 1000 documents...
Generated 1500 documents...
Generated 2000 documents...
Generated 2500 documents...
Generated 3000 documents...
Generated 3500 documents...

Total documents generated: 4000

Saving to enterprise_supermarket_4000_docs.csv...
✓ Dataset saved successfully!
✓ File: enterprise_supermarket_4000_docs.csv
✓ Total documents: 4000

==============================================================
DATASET STATISTICS
==============================================================
Total Documents: 4000
Categories: 12
Departments: 15
Stores: 50
Average Word Count: 500
==============================================================
```

### Step 7: Run the Application

```bash
streamlit run app.py
```

The application will automatically open in your default browser at `http://localhost:8501`

## 📊 Dataset Details

### Categories (12 total):
1. Inventory Management
2. Sales Analytics
3. Customer Intelligence
4. Supply Chain
5. Product Management
6. Operations
7. Human Resources
8. Finance
9. Marketing
10. Quality Control
11. Technology
12. Sustainability

### Departments (15 total):
- Fresh Produce, Bakery, Meat & Seafood, Dairy, Frozen Foods
- Beverages, Grocery, Health & Beauty, Household, Electronics
- Clothing, Pharmacy, Deli, Customer Service, Corporate

### Stores:
- 50 stores (Store-001 to Store-050)

### Regions:
- North, South, East, West, Central

### Document Content:
- **500+ words** per document
- Realistic supermarket operations data
- Includes metrics, analysis, recommendations
- Searchable metadata and tags

## 🔍 How to Use the Application

### 1. Basic Search
- Enter keywords in the search box (e.g., "inventory management", "sales report")
- Click "Search" button
- View ranked results with relevance scores

### 2. Advanced Filtering
Use the sidebar to filter by:
- **Category**: Narrow down by business area
- **Department**: Focus on specific departments
- **Store**: View documents from particular stores
- **Region**: Regional analysis
- **Date Range**: Time-based filtering

### 3. View Documents
- Each search result shows:
  - Document title and ID
  - Category, department, store info
  - Relevance score (% match)
  - Word count and date
- Click "View Document Preview" to read content
- Click "Open Full Document" to access the full file (clickable link)
- Click "Copy Link" to copy the document URL

### 4. Browse Mode
- Click "Show Random Documents" to explore the dataset
- Great for discovering documents without specific queries









