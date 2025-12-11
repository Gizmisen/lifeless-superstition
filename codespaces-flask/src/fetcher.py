from flask import jsonify
import requests

API_URL = "https://api.qpartners.kz/api/public/trade/buys"

def fetch_all_procurements():
    try:
        response = requests.get(API_URL)
        response.raise_for_status()
        return response.json().get('data', [])
    except requests.RequestException as e:
        print(f"Error fetching procurements: {e}")
        return []

def fetch_trade_details(trade_id):
    try:
        response = requests.get(f"https://api.qpartners.kz/api/public/trade/buy/{trade_id}")
        response.raise_for_status()
        return response.json().get('data', {})
    except requests.RequestException as e:
        print(f"Error fetching trade details for {trade_id}: {e}")
        return {}