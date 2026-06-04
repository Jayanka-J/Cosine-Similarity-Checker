import streamlit as st
import pandas as pd
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import re
from datetime import datetime
import streamlit.components.v1 as components
import os

# Page configuration
st.set_page_config(
    page_title="Enterprise Supermarket IR System",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
        font-weight: bold;
    }
    .search-stats {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 1rem 0;
    }
    .filter-section {
        background-color: #f8f9fa;
        padding: 1rem;
        border-radius: 0.5rem;
        margin-bottom: 1rem;
    }
    /* Improve tab styling */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    .stTabs [data-baseweb="tab"] {
        padding: 10px 20px;
        background-color: #f0f2f6;
        border-radius: 4px;
    }
    .stTabs [aria-selected="true"] {
        background-color: #1f77b4;
        color: white;
    }
</style>
""", unsafe_allow_html=True)

@st.cache_data
def load_data():
    """Load the dataset with caching - supports both document and product datasets"""
    
    # Try to load product dataset first
    if os.path.exists('supermarket_products_4000.csv'):
        df = pd.read_csv('supermarket_products_4000.csv')
        st.session_state['dataset_type'] = 'products'
        return df
    # Fallback to document dataset
    elif os.path.exists('enterprise_supermarket_4000_docs.csv'):
        df = pd.read_csv('enterprise_supermarket_4000_docs.csv')
        st.session_state['dataset_type'] = 'documents'
        return df
    else:
        st.error("⚠️ No dataset file found! Please run either product_dataset_generator.py or dataset_generator.py first.")
        st.stop()

@st.cache_resource
def build_search_index(df):
    """Build TF-IDF search index - works with both products and documents"""
    dataset_type = st.session_state.get('dataset_type', 'documents')
    
    if dataset_type == 'products':
        # For products: combine product name, description, category, tags
        df['search_text'] = (
            df['product_name'] + ' ' + 
            df['description'] + ' ' + 
            df['category'] + ' ' + 
            df['subcategory'] + ' ' +
            df['tags']
        )
    else:
        # For documents: combine title, content, tags, doc_type, department
        df['search_text'] = (
            df['title'] + ' ' + 
            df['content'] + ' ' + 
            df['tags'] + ' ' + 
            df['doc_type'] + ' ' + 
            df['department']
        )
    
    vectorizer = TfidfVectorizer(
        max_features=5000,
        ngram_range=(1, 2),
        stop_words='english',
        min_df=2
    )
    
    tfidf_matrix = vectorizer.fit_transform(df['search_text'])
    return vectorizer, tfidf_matrix

def search_documents(query, vectorizer, tfidf_matrix, df, top_k=20):
    """
    Search documents using TF-IDF and Cosine Similarity
    
    Returns documents ranked by cosine similarity score
    """
    # Transform query to TF-IDF vector
    query_vec = vectorizer.transform([query])
    
    # Calculate cosine similarity between query and all documents
    # Cosine similarity ranges from -1 to 1, but for TF-IDF it's 0 to 1
    # where 1 = identical, 0 = no similarity
    similarities = cosine_similarity(query_vec, tfidf_matrix).flatten()
    
    # Get indices of top K results sorted by similarity (descending)
    top_indices = similarities.argsort()[-top_k:][::-1]
    
    # Create results dataframe with similarity scores
    results = df.iloc[top_indices].copy()
    results['cosine_similarity'] = similarities[top_indices]
    results['relevance_score'] = similarities[top_indices]  # Keep for compatibility
    
    # Filter out very low scores (less than 1% similarity)
    results = results[results['cosine_similarity'] > 0.01]
    
    # Add ranking information
    results['rank'] = range(1, len(results) + 1)
    
    return results

def filter_dataframe(df, categories, departments_or_subcategories, stores, regions_or_stock, date_range_or_price, dataset_type='documents'):
    """Apply filters to dataframe - works with both products and documents"""
    filtered_df = df.copy()
    
    # Common filters
    if categories and 'All' not in categories:
        filtered_df = filtered_df[filtered_df['category'].isin(categories)]
    
    if dataset_type == 'products':
        # Product-specific filters
        if departments_or_subcategories and 'All' not in departments_or_subcategories:
            filtered_df = filtered_df[filtered_df['subcategory'].isin(departments_or_subcategories)]
        
        if stores and 'All' not in stores:
            filtered_df = filtered_df[filtered_df['store_location'].isin(stores)]
        
        if regions_or_stock and 'All' not in regions_or_stock:
            filtered_df = filtered_df[filtered_df['stock_status'].isin(regions_or_stock)]
        
        if date_range_or_price:
            filtered_df['price_numeric'] = filtered_df['price'].str.replace('$', '').astype(float)
            filtered_df = filtered_df[
                (filtered_df['price_numeric'] >= date_range_or_price[0]) &
                (filtered_df['price_numeric'] <= date_range_or_price[1])
            ]
    else:
        # Document-specific filters
        if departments_or_subcategories and 'All' not in departments_or_subcategories:
            filtered_df = filtered_df[filtered_df['department'].isin(departments_or_subcategories)]
        
        if stores and 'All' not in stores:
            filtered_df = filtered_df[filtered_df['store'].isin(stores)]
        
        if regions_or_stock and 'All' not in regions_or_stock:
            filtered_df = filtered_df[filtered_df['region'].isin(regions_or_stock)]
        
        if date_range_or_price and len(date_range_or_price) == 2:
            filtered_df['created_date'] = pd.to_datetime(filtered_df['created_date'])
            filtered_df = filtered_df[
                (filtered_df['created_date'] >= pd.to_datetime(date_range_or_price[0])) &
                (filtered_df['created_date'] <= pd.to_datetime(date_range_or_price[1]))
            ]
    
    return filtered_df

def display_product(product, rank):
    """Display a single product result with pricing and stock info"""
    
    # Calculate similarity metrics
    cosine_sim = product['cosine_similarity']
    relevance_pct = cosine_sim * 100
    
    # Determine color based on similarity score
    if cosine_sim >= 0.7:
        score_color = "#4CAF50"  # Green - High similarity
        quality = "Perfect Match"
        bar_gradient = "linear-gradient(90deg, #4CAF50 0%, #8BC34A 100%)"
    elif cosine_sim >= 0.4:
        score_color = "#2196F3"  # Blue - Good similarity
        quality = "Great Match"
        bar_gradient = "linear-gradient(90deg, #2196F3 0%, #64B5F6 100%)"
    elif cosine_sim >= 0.2:
        score_color = "#FF9800"  # Orange - Fair similarity
        quality = "Good Match"
        bar_gradient = "linear-gradient(90deg, #FF9800 0%, #FFB74D 100%)"
    else:
        score_color = "#F44336"  # Red - Low similarity
        quality = "Related Item"
        bar_gradient = "linear-gradient(90deg, #F44336 0%, #EF5350 100%)"
    
    # Stock status color
    stock_color = "#4CAF50" if product['stock_status'] == "In Stock" else ("#FF9800" if product['stock_status'] == "Low Stock" else "#F44336")
    
    # Create a container for the product card
    with st.container():
        # Header section
        col_rank, col_content, col_price_stock = st.columns([0.5, 5, 2])
        
        with col_rank:
            st.markdown(f"""
                <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                            color: white; padding: 0.6rem; border-radius: 50%; 
                            font-weight: bold; font-size: 1.2rem; text-align: center; 
                            width: 50px; height: 50px; display: flex; 
                            align-items: center; justify-content: center;">
                    #{rank}
                </div>
            """, unsafe_allow_html=True)
        
        with col_content:
            st.markdown(f"### 🛍️ {product['product_name']}")
            st.markdown(f"""
                **🏷️ SKU:** {product['sku']} | **📁 Category:** {product['category']} > {product['subcategory']}  
                **🏪 Store:** {product['store_location']} | **📍 Location:** {product['aisle']} | **📅 Restocked:** {product['last_restocked']}
            """)
        
        with col_price_stock:
            st.markdown(f"""
                <div style="text-align: center; padding: 0.5rem;">
                    <div style="background-color: #1f77b4; color: white; 
                                padding: 0.5rem 1rem; border-radius: 0.4rem; 
                                font-weight: bold; font-size: 1.4rem; margin-bottom: 0.5rem;">
                        {product['price']}
                    </div>
                    <div style="background-color: {stock_color}; color: white;
                                padding: 0.3rem 0.6rem; border-radius: 0.3rem; 
                                font-size: 0.85rem; font-weight: 600;">
                        {product['stock_status']} ({product['stock_quantity']} units)
                    </div>
                </div>
            """, unsafe_allow_html=True)
        
        # Match score bar
        col_score1, col_score2 = st.columns([5, 2])
        with col_score1:
            st.markdown(f"""
                <div style="margin: 0.5rem 0;">
                    <div style="font-weight: 600; font-size: 0.9rem; margin-bottom: 0.3rem; color: #555;">
                        🎯 Match Score: <strong>{cosine_sim:.4f}</strong> ({relevance_pct:.1f}%)
                    </div>
                    <div style="background-color: #e0e0e0; border-radius: 10px; height: 20px; overflow: hidden;">
                        <div style="background: {bar_gradient}; 
                                    height: 100%; width: {min(relevance_pct, 100):.2f}%; 
                                    display: flex; align-items: center; 
                                    padding-left: 0.5rem; color: white; 
                                    font-weight: bold; font-size: 0.8rem;">
                            {quality}
                        </div>
                    </div>
                </div>
            """, unsafe_allow_html=True)
        
        with col_score2:
            if product['stock_status'] == "In Stock":
                st.button("🛒 Add to Cart", key=f"cart_{product['product_id']}", use_container_width=True)
            else:
                st.button("🔔 Notify Me", key=f"notify_{product['product_id']}", use_container_width=True, disabled=True)
        
        # Tabbed interface for product details
        tab1, tab2, tab3 = st.tabs(["📄 Product Details", "📊 Product Info", "ℹ️ Why This Match?"])
        
        with tab1:
            st.markdown("#### Product Description")
            st.markdown(f"""
                <div style="background-color: #f8f9fa; padding: 1.5rem; 
                            border-radius: 0.5rem; border-left: 4px solid {score_color};">
                    <p style="line-height: 1.8; color: #333; margin: 0; white-space: pre-wrap;">
{product['description']}
                    </p>
                </div>
            """, unsafe_allow_html=True)
            
            st.markdown("---")
            col1, col2 = st.columns(2)
            with col1:
                st.button("📋 View Full Ingredients", key=f"ingredients_{product['product_id']}")
            with col2:
                st.button("⭐ Read Customer Reviews", key=f"reviews_{product['product_id']}")
        
        with tab2:
            st.markdown("#### Product Specifications")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.metric("💰 Price", product['price'])
                st.metric("🏷️ SKU", product['sku'])
                st.metric("📁 Category", product['category'])
                st.metric("🏢 Subcategory", product['subcategory'])
            
            with col2:
                st.metric("📦 Stock Quantity", f"{product['stock_quantity']} units")
                st.metric("📍 Aisle Location", product['aisle'])
                st.metric("🏪 Store", product['store_location'])
                st.metric("📅 Last Restocked", product['last_restocked'])
            
            st.markdown("---")
            st.markdown("#### Product Tags")
            st.info(product['tags'])
            
            st.markdown("---")
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("🎯 Match Score", f"{cosine_sim:.4f}")
            with col2:
                st.metric("📊 Match %", f"{relevance_pct:.1f}%")
            with col3:
                st.metric("🏆 Rank", f"#{rank}")
        
        with tab3:
            st.markdown("#### Understanding Your Match")
            
            st.markdown(f"""
                <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                            color: white; padding: 1.5rem; border-radius: 0.5rem; margin-bottom: 1rem;">
                    <h4 style="margin-top: 0; color: white;">🎯 Match Score: {cosine_sim:.4f}</h4>
                    <p style="font-size: 1.1rem; margin: 0.5rem 0;">This product is a <strong>{quality}</strong> for your search!</p>
                    <p style="margin: 0; opacity: 0.9;">Relevance: <strong>{relevance_pct:.1f}%</strong></p>
                </div>
            """, unsafe_allow_html=True)
            
            st.markdown("""
                **How we calculate match scores:**
                
                Our search system analyzes:
                - 🏷️ Product name similarity to your search
                - 📝 Product description relevance
                - 📁 Category and subcategory matching
                - 🔖 Tag and keyword alignment
                
                **Match Quality Guide:**
                - **0.7-1.0** 🟢 Perfect/Excellent - Exactly what you searched for
                - **0.4-0.7** 🔵 Great/Good - Very relevant to your search
                - **0.2-0.4** 🟡 Good/Related - Somewhat relevant, alternative options
                - **0.0-0.2** 🔴 Related - Loosely related items
            """)
            
            if cosine_sim >= 0.7:
                st.success("🟢 **Perfect Match!** This product closely matches your search query. Highly recommended!")
            elif cosine_sim >= 0.4:
                st.info("🔵 **Great Match!** This product is very relevant to what you're looking for.")
            elif cosine_sim >= 0.2:
                st.warning("🟡 **Good Match.** This product is related to your search and might interest you.")
            else:
                st.error("🔴 **Related Item.** This product has some relevance but may not be exactly what you need.")
        
        st.markdown("---")

def display_document(doc, rank):
    """Display a single document result with enhanced cosine similarity visualization"""
    
    # Calculate similarity metrics
    cosine_sim = doc['cosine_similarity']
    relevance_pct = cosine_sim * 100
    
    # Determine color based on similarity score
    if cosine_sim >= 0.7:
        score_color = "#4CAF50"  # Green - High similarity
        quality = "Excellent Match"
        bar_gradient = "linear-gradient(90deg, #4CAF50 0%, #8BC34A 100%)"
    elif cosine_sim >= 0.4:
        score_color = "#2196F3"  # Blue - Good similarity
        quality = "Good Match"
        bar_gradient = "linear-gradient(90deg, #2196F3 0%, #64B5F6 100%)"
    elif cosine_sim >= 0.2:
        score_color = "#FF9800"  # Orange - Fair similarity
        quality = "Fair Match"
        bar_gradient = "linear-gradient(90deg, #FF9800 0%, #FFB74D 100%)"
    else:
        score_color = "#F44336"  # Red - Low similarity
        quality = "Low Match"
        bar_gradient = "linear-gradient(90deg, #F44336 0%, #EF5350 100%)"
    
    # Create a container for the document card
    with st.container():
        # Header section
        col_rank, col_content, col_score = st.columns([0.5, 6, 1.5])
        
        with col_rank:
            st.markdown(f"""
                <div style="background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%); 
                            color: white; padding: 0.6rem; border-radius: 50%; 
                            font-weight: bold; font-size: 1.2rem; text-align: center; 
                            width: 50px; height: 50px; display: flex; 
                            align-items: center; justify-content: center;">
                    #{rank}
                </div>
            """, unsafe_allow_html=True)
        
        with col_content:
            st.markdown(f"### {doc['title']}")
            st.markdown(f"""
                **📄 ID:** {doc['doc_id']} | **📁 Category:** {doc['category']} | **🏢 Department:** {doc['department']}  
                **🏪 Store:** {doc['store']} | **🌍 Region:** {doc['region']} | **📅 Date:** {doc['created_date']} | **📝 Words:** {doc['word_count']}
            """)
        
        with col_score:
            st.markdown(f"""
                <div style="text-align: center; padding: 0.5rem;">
                    <div style="background-color: {score_color}; color: white; 
                                padding: 0.4rem 0.8rem; border-radius: 0.4rem; 
                                font-weight: bold; font-size: 1.1rem; margin-bottom: 0.3rem;">
                        {relevance_pct:.1f}%
                    </div>
                    <div style="font-size: 0.8rem; color: #666; font-weight: 600;">
                        {quality}
                    </div>
                </div>
            """, unsafe_allow_html=True)
        
        # Similarity progress bar
        st.markdown(f"""
            <div style="margin: 1rem 0;">
                <div style="font-weight: 600; font-size: 0.9rem; margin-bottom: 0.5rem; color: #555;">
                    🎯 Cosine Similarity Score: <strong>{cosine_sim:.4f}</strong>
                </div>
                <div style="background-color: #e0e0e0; border-radius: 10px; height: 24px; overflow: hidden;">
                    <div style="background: {bar_gradient}; 
                                height: 100%; width: {min(relevance_pct, 100):.2f}%; 
                                display: flex; align-items: center; 
                                padding-left: 0.5rem; color: white; 
                                font-weight: bold; font-size: 0.85rem; 
                                transition: width 0.5s ease;">
                        {relevance_pct:.2f}%
                    </div>
                </div>
            </div>
        """, unsafe_allow_html=True)
        
        # Tabbed interface for document viewing
        tab1, tab2, tab3 = st.tabs(["📄 View Full Document", "📊 Metadata & Metrics", "ℹ️ About Similarity"])
        
        with tab1:
            st.markdown("#### Complete Document Content")
            
            # Display full document in a scrollable container
            st.markdown(f"""
                <div style="background-color: #f8f9fa; padding: 1.5rem; 
                            border-radius: 0.5rem; border-left: 4px solid {score_color}; 
                            max-height: 600px; overflow-y: auto;">
                    <pre style="white-space: pre-wrap; font-family: 'Courier New', monospace; 
                                font-size: 0.9rem; line-height: 1.6; color: #333; margin: 0;">
{doc['content']}
                    </pre>
                </div>
            """, unsafe_allow_html=True)
            
            # Download button
            st.download_button(
                label="💾 Download Document as Text",
                data=doc['content'],
                file_name=f"{doc['doc_id']}_{doc['title'].replace(' ', '_')[:50]}.txt",
                mime="text/plain",
                key=f"download_{doc['doc_id']}"
            )
            
            # Copy button
            if st.button("📋 Copy Content to Clipboard", key=f"copy_content_{doc['doc_id']}"):
                st.code(doc['content'], language=None)
                st.success("✅ Content displayed above - you can now copy it!")
        
        with tab2:
            st.markdown("#### Document Metadata")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.metric("📄 Document ID", doc['doc_id'])
                st.metric("📁 Category", doc['category'])
                st.metric("🏢 Department", doc['department'])
                st.metric("🏪 Store", doc['store'])
                st.metric("🌍 Region", doc['region'])
            
            with col2:
                st.metric("📅 Created Date", doc['created_date'].strftime("%Y-%m-%d"))

                st.metric("📝 Word Count", f"{doc['word_count']:,}")
                st.metric("🎯 Cosine Similarity", f"{cosine_sim:.6f}")
                st.metric("📊 Match Percentage", f"{relevance_pct:.2f}%")
                st.metric("🏆 Search Rank", f"#{rank}")
            
            st.markdown("---")
            st.markdown("#### Document Tags")
            st.info(doc['tags'])
            
            st.markdown("#### Reference Link")
            st.code(doc['document_link'], language=None)
        
        with tab3:
            st.markdown("#### Understanding Cosine Similarity")
            
            st.markdown(f"""
                <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                            color: white; padding: 1.5rem; border-radius: 0.5rem; margin-bottom: 1rem;">
                    <h4 style="margin-top: 0; color: white;">📐 This Document's Similarity Score</h4>
                    <p style="font-size: 2rem; font-weight: bold; margin: 0.5rem 0;">{cosine_sim:.4f}</p>
                    <p style="margin: 0; opacity: 0.9;">Represents <strong>{relevance_pct:.2f}%</strong> similarity to your search query</p>
                </div>
            """, unsafe_allow_html=True)
            
            st.markdown("""
                **What does cosine similarity measure?**
                
                Cosine similarity measures the cosine of the angle between two vectors (your query and this document) 
                in the TF-IDF feature space. It ranges from 0 to 1:
                
                - **1.0** = Perfect match (identical content)
                - **0.7-1.0** 🟢 = Excellent match (highly relevant)
                - **0.4-0.7** 🔵 = Good match (relevant content)
                - **0.2-0.4** 🟡 = Fair match (somewhat relevant)
                - **0.0-0.2** 🔴 = Low match (minimal relevance)
                
                **Why is it useful?**
                - ✅ Length-independent (long and short documents compared fairly)
                - ✅ Focuses on content similarity, not document size
                - ✅ Industry-standard for information retrieval
                - ✅ Fast computation even with thousands of documents
                
                **How to interpret this score?**
            """)
            
            if cosine_sim >= 0.7:
                st.success("🟢 **Excellent Match!** This document is highly relevant to your query. The content closely matches what you're looking for.")
            elif cosine_sim >= 0.4:
                st.info("🔵 **Good Match!** This document contains relevant information related to your search.")
            elif cosine_sim >= 0.2:
                st.warning("🟡 **Fair Match.** This document has some relevance but may not be exactly what you need.")
            else:
                st.error("🔴 **Low Match.** This document has minimal relevance to your search query.")
        
        st.markdown("---")

def main():
    # Header
    st.markdown('<div class="main-header">🛒 Enterprise Supermarket IR System</div>', unsafe_allow_html=True)
    st.markdown("### 🎯Cosine Similarity Ranking")
    
    # Add explanation of the ranking approach
    with st.expander("📊 How Does Product Search Work?", expanded=False):
        st.markdown("""
        #### Understanding Our Product Search Algorithm
        
        **1. TF-IDF (Term Frequency-Inverse Document Frequency)**
        - Converts product descriptions and your search into numerical vectors
        - Gives higher weight to distinctive product features
        - Reduces weight of common words like "the", "is", "and"
        
        **2. Cosine Similarity**
        - Measures how similar your search is to each product
        - Formula: `cos(θ) = (A · B) / (||A|| × ||B||)`
        - Range: 0 (no match) to 1 (perfect match)
        - **Finds the most relevant products** based on your search terms
        
        **3. Search Process**
        ```
        Step 1: You search for "organic bananas"
        Step 2: System finds all products matching those words
        Step 3: Products ranked by relevance (best matches first)
        Step 4: You see the top results with prices and stock info
        ```
        
        **Search Tips:**
        - 🔍 Use product names: "chicken breast", "whole milk", "bread"
        - 🏷️ Include brands: "organic", "fresh", "premium"
        - 📦 Add details: "cheddar cheese", "frozen pizza", "orange juice"
        - 🎯 Be specific: "ribeye steak" finds better matches than just "meat"
        
        **Score Interpretation:**
        - **0.7 - 1.0** 🟢 Excellent match - exactly what you're looking for!
        - **0.4 - 0.7** 🔵 Good match - very relevant products
        - **0.2 - 0.4** 🟡 Fair match - related products
        - **0.0 - 0.2** 🔴 Low match - loosely related
        """)
    
    st.markdown("---")
    
    # Load data and build index
    with st.spinner("Loading dataset and building search index..."):
        df = load_data()
        vectorizer, tfidf_matrix = build_search_index(df)
    
    # Sidebar filters
    st.sidebar.title("🔍 Search Filters")
    
    dataset_type = st.session_state.get('dataset_type', 'documents')
    
    # Get unique values based on dataset type
    if dataset_type == 'products':
        all_categories = ['All'] + sorted(df['category'].unique().tolist())
        all_subcategories = ['All'] + sorted(df['subcategory'].unique().tolist())
        all_stores = ['All'] + sorted(df['store_location'].unique().tolist())
        
        # Filter controls for products
        st.sidebar.markdown("### Filter by:")
        selected_categories = st.sidebar.multiselect("Category", all_categories, default=['All'])
        selected_subcategories = st.sidebar.multiselect("Subcategory", all_subcategories, default=['All'])
        selected_stores = st.sidebar.multiselect("Store", all_stores, default=['All'])
        
        # Stock status filter
        stock_options = ['All', 'In Stock', 'Low Stock', 'Out of Stock']
        selected_stock = st.sidebar.multiselect("Stock Status", stock_options, default=['All'])
        
        # Price range filter
        st.sidebar.markdown("### Price Range:")
        # Extract numeric prices
        df['price_numeric'] = df['price'].str.replace('$', '').astype(float)
        min_price = float(df['price_numeric'].min())
        max_price = float(df['price_numeric'].max())
        price_range = st.sidebar.slider(
            "Select price range",
            min_value=min_price,
            max_value=max_price,
            value=(min_price, max_price),
            format="$%.2f"
        )
        
        selected_departments = None
        selected_regions = None
    else:
        all_categories = ['All'] + sorted(df['category'].unique().tolist())
        all_departments = ['All'] + sorted(df['department'].unique().tolist())
        all_stores = ['All'] + sorted(df['store'].unique().tolist())
        all_regions = ['All'] + sorted(df['region'].unique().tolist())
        
        # Filter controls for documents
        st.sidebar.markdown("### Filter by:")
        selected_categories = st.sidebar.multiselect("Category", all_categories, default=['All'])
        selected_departments = st.sidebar.multiselect("Department", all_departments, default=['All'])
        selected_stores = st.sidebar.multiselect("Store", all_stores, default=['All'])
        selected_regions = st.sidebar.multiselect("Region", all_regions, default=['All'])
        
        selected_subcategories = None
        selected_stock = None
        price_range = None
    
    # Date range filter (documents) or handled in price (products)
    if dataset_type == 'documents':
        st.sidebar.markdown("### Date Range:")
        df['created_date'] = pd.to_datetime(df['created_date'])
        min_date = df['created_date'].min().date()
        max_date = df['created_date'].max().date()
        
        date_range = st.sidebar.date_input(
            "Select date range",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date
        )
    else:
        date_range = None
    
    # Search section
    st.markdown("### 🔎 Search Products")
    
    dataset_type = st.session_state.get('dataset_type', 'documents')
    placeholder_text = "e.g., organic bananas, chicken breast, whole wheat bread, Greek yogurt..." if dataset_type == 'products' else "e.g., inventory management, sales report, customer analytics..."
    
    col1, col2 = st.columns([4, 1])
    with col1:
        query = st.text_input(
            "Enter search query",
            placeholder=placeholder_text,
            label_visibility="collapsed"
        )
    with col2:
        num_results = st.selectbox("Results", [10, 20, 50, 100], index=1)
    
    # Search button
    search_clicked = st.button("🔍 Search", type="primary", use_container_width=True)
    
    # Apply filters
    filter_param = price_range if dataset_type == 'products' else (date_range if len(date_range) == 2 else None) if dataset_type == 'documents' else None
    
    filtered_df = filter_dataframe(
        df, 
        selected_categories, 
        selected_subcategories if dataset_type == 'products' else selected_departments,
        selected_stores, 
        selected_stock if dataset_type == 'products' else selected_regions,
        filter_param,
        dataset_type
    )
    
    # Rebuild index for filtered data if filters applied
    if len(filtered_df) < len(df):
        vectorizer_filtered, tfidf_matrix_filtered = build_search_index(filtered_df)
    else:
        vectorizer_filtered, tfidf_matrix_filtered = vectorizer, tfidf_matrix
    
    # Display statistics
    stats_label = "Products" if dataset_type == 'products' else "Documents"
    category_label = "Categories" if dataset_type == 'products' else "Categories"
    dept_label = "Subcategories" if dataset_type == 'products' else "Departments"
    store_label = "Stores"
    
    dept_count = df['subcategory'].nunique() if dataset_type == 'products' else df['department'].nunique()
    store_col = 'store_location' if dataset_type == 'products' else 'store'
    
    st.markdown(f"""
    <div class="search-stats">
        <strong>📊 Dataset Statistics:</strong><br>
        Total {stats_label}: {len(df):,} | 
        Filtered {stats_label}: {len(filtered_df):,} | 
        {category_label}: {df['category'].nunique()} | 
        {dept_label}: {dept_count} | 
        {store_label}: {df[store_col].nunique()}
    </div>
    """, unsafe_allow_html=True)
    
    # Search results
    if search_clicked and query:
        dataset_type = st.session_state.get('dataset_type', 'documents')
        search_label = "🔍 Searching products..." if dataset_type == 'products' else "🔍 Calculating cosine similarity for all documents..."
        
        with st.spinner(search_label):
            results = search_documents(query, vectorizer_filtered, tfidf_matrix_filtered, filtered_df, num_results)
        
        if len(results) > 0:
            # Calculate statistics
            avg_similarity = results['cosine_similarity'].mean()
            max_similarity = results['cosine_similarity'].max()
            min_similarity = results['cosine_similarity'].min()
            
            result_label = "products" if dataset_type == 'products' else "documents"
            st.success(f"✅ Found {len(results)} relevant {result_label}")
            
            # Display similarity statistics
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric(f"📊 {result_label.title()} Found", f"{len(results)}")
            with col2:
                st.metric("🏆 Best Match", f"{max_similarity:.4f}")
            with col3:
                st.metric("📈 Average Match", f"{avg_similarity:.4f}")
            with col4:
                st.metric("📉 Lowest Match", f"{min_similarity:.4f}")
            
            # Display results
            st.markdown("---")
            if dataset_type == 'products':
                st.markdown("### 🛍️ Product Results (Ranked by Relevance)")
            else:
                st.markdown("### 📋 Search Results (Ranked by Cosine Similarity)")
            
            for idx, (_, item) in enumerate(results.iterrows(), 1):
                if dataset_type == 'products':
                    display_product(item, idx)
                else:
                    display_document(item, idx)
        else:
            st.warning("⚠️ No results found. Try different keywords or adjust filters.")
    
    elif not query and search_clicked:
        st.info("ℹ️ Please enter a search query")
    
    # Browse mode - show random samples
    else:
        st.markdown("---")
        st.markdown("### 📚 Browse Sample Documents")
        st.info("💡 Enter a search query above or browse random documents below")
        
        if st.button("🎲 Show Random Documents"):
            sample_docs = filtered_df.sample(min(10, len(filtered_df)))
            sample_docs['cosine_similarity'] = 0.5  # Neutral score for browsing
            sample_docs['relevance_score'] = 0.5  # Keep for compatibility
            
            for idx, (_, doc) in enumerate(sample_docs.iterrows(), 1):
                display_document(doc, idx)
    
    # Footer
    st.markdown("---")
    st.markdown("""
    <div style="text-align: center; color: #666; padding: 1rem;">
        <strong>Enterprise Supermarket IR System</strong> | 
        Version 2.0 | 
        Powered by TF-IDF & Cosine Similarity Ranking | 
        Built with Streamlit & scikit-learn
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()