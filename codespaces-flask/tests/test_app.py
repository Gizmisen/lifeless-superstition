from flask import Flask, jsonify
import pytest
import json
import os

# Import the Flask app from app.py
from app import app, load_cache, save_cache, fetch_all_procurements

@pytest.fixture
def client():
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client

def test_index(client):
    """Test the index route."""
    response = client.get('/')
    assert response.status_code == 200
    assert b'<!doctype html>' in response.data

def test_api_procurements(client):
    """Test the procurements API."""
    response = client.get('/api/procurements')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['success'] is True
    assert isinstance(data['procurements'], list)

def test_refresh(client):
    """Test the refresh route."""
    response = client.get('/refresh')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['success'] is True

def test_download_all(client):
    """Test the download all route."""
    response = client.get('/download-all')
    assert response.status_code == 200
    assert response.headers['Content-Disposition'].startswith('attachment; filename=')

def test_download_documents(client):
    """Test the download documents route."""
    # Assuming there is at least one procurement in the cache
    data = load_cache()
    if data:
        trade_id = data[0]['id']
        response = client.get(f'/download-documents/{trade_id}')
        assert response.status_code == 200
        assert response.headers['Content-Disposition'].startswith('attachment; filename=')

def test_download_single(client):
    """Test the download single document route."""
    url = 'https://example.com/document.pdf'  # Replace with a valid URL for testing
    response = client.get(f'/download-document?url={url}&name=document.pdf')
    assert response.status_code == 200
    assert response.headers['Content-Disposition'] == 'attachment; filename=document.pdf'