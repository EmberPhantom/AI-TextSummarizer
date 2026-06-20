import os
import re

def count_words(text: str) -> int:
    """
    Count the number of words in a string.
    """
    if not text or not text.strip():
        return 0
    # Clean text and split by spaces
    words = re.findall(r'\b\w+\b', text)
    return len(words)

def count_characters(text: str) -> int:
    """
    Count the number of characters in a string (including spaces).
    """
    if not text:
        return 0
    return len(text)

def calculate_reduction(original_count: int, summary_count: int) -> float:
    """
    Calculate the percentage reduction in word count.
    Formula: ((Original - Summary) / Original) * 100
    """
    if original_count <= 0:
        return 0.0
    if summary_count >= original_count:
        return 0.0
    reduction = ((original_count - summary_count) / original_count) * 100
    return round(reduction, 2)

def save_file(filepath: str, content: str) -> bool:
    """
    Save content to a specified file. Creates parent directories if they don't exist.
    Returns True if successful, False otherwise.
    """
    try:
        # Create directory if it doesn't exist
        directory = os.path.dirname(filepath)
        if directory and not os.path.exists(directory):
            os.makedirs(directory, exist_ok=True)
            
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        return True
    except Exception as e:
        print(f"Error saving file: {e}")
        return False
