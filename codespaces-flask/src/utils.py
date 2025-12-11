from datetime import datetime

def format_date(date_str):
    """Convert a date string to a datetime object."""
    return datetime.strptime(date_str, '%Y-%m-%d') if date_str else None

def safe_filename(filename):
    """Sanitize a filename by removing invalid characters."""
    return re.sub(r'[<>:"/\\|?*]', '_', filename)

def log_message(message):
    """Log a message with a timestamp."""
    print(f"{datetime.now().isoformat()}: {message}")