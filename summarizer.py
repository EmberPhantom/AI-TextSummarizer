import re
import torch
from transformers import pipeline, AutoTokenizer, AutoModelForSeq2SeqLM

class TextSummarizer:
    def __init__(self, model_name="t5-small"):
        """
        Initialize the summarizer. The model is not loaded until load_model() is called.
        Default model is 't5-small'.
        """
        self.model_name = model_name
        # Auto-detect CUDA if GPU is available
        self.device = 0 if torch.cuda.is_available() else -1
        self.tokenizer = None
        self.model = None
        self.summarizer_pipeline = None

    def load_model(self, progress_callback=None):
        """
        Load tokenizer and model from local cache or download them.
        Use progress_callback to send updates to the UI.
        """
        if self.summarizer_pipeline is not None:
            return True
            
        try:
            if progress_callback:
                progress_callback(f"Loading tokenizer for {self.model_name}...")
            self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
            
            if progress_callback:
                progress_callback(f"Loading model weight for {self.model_name} (this may take time on first run)...")
            self.model = AutoModelForSeq2SeqLM.from_pretrained(self.model_name)
            
            if progress_callback:
                progress_callback("Configuring inference pipeline...")
            self.summarizer_pipeline = pipeline(
                "summarization",
                model=self.model,
                tokenizer=self.tokenizer,
                device=self.device
            )
            if progress_callback:
                progress_callback("Model loaded successfully!")
            return True
        except Exception as e:
            if progress_callback:
                progress_callback(f"Error loading model: {str(e)}")
            raise e

    def change_model(self, model_name, progress_callback=None):
        """
        Change model and reload it.
        """
        if self.model_name == model_name and self.summarizer_pipeline is not None:
            return True
        self.model_name = model_name
        self.tokenizer = None
        self.model = None
        self.summarizer_pipeline = None
        return self.load_model(progress_callback)

    def _split_into_sentences(self, text: str) -> list:
        """
        Helper function to split text into sentences using simple regex.
        """
        # Split by sentence-ending punctuation followed by space or newline
        sentences = re.split(r'(?<=[.!?])\s+', text.strip())
        return [s.strip() for s in sentences if s.strip()]

    def _chunk_text(self, text: str, max_tokens: int = 400) -> list:
        """
        Split text into chunks of sentences where each chunk contains at most max_tokens tokens.
        This prevents overflow issues.
        """
        sentences = self._split_into_sentences(text)
        chunks = []
        current_chunk = []
        current_token_count = 0

        for sentence in sentences:
            # Tokenize the sentence to find its length
            sentence_tokens = len(self.tokenizer.tokenize(sentence))
            
            # If a single sentence exceeds the token limit, we have to split it by words
            if sentence_tokens > max_tokens:
                # Add current chunk if not empty
                if current_chunk:
                    chunks.append(" ".join(current_chunk))
                    current_chunk = []
                    current_token_count = 0
                
                # Split the long sentence by words
                words = sentence.split()
                temp_chunk = []
                temp_tokens = 0
                for word in words:
                    word_tokens = len(self.tokenizer.tokenize(word))
                    if temp_tokens + word_tokens > max_tokens:
                        chunks.append(" ".join(temp_chunk))
                        temp_chunk = [word]
                        temp_tokens = word_tokens
                    else:
                        temp_chunk.append(word)
                        temp_tokens += word_tokens
                if temp_chunk:
                    chunks.append(" ".join(temp_chunk))
                continue

            # Check if adding the sentence would exceed the token limit
            if current_token_count + sentence_tokens > max_tokens:
                chunks.append(" ".join(current_chunk))
                current_chunk = [sentence]
                current_token_count = sentence_tokens
            else:
                current_chunk.append(sentence)
                current_token_count += sentence_tokens

        # Append last remaining chunk
        if current_chunk:
            chunks.append(" ".join(current_chunk))

        return chunks

    def summarize(self, text: str, progress_callback=None) -> str:
        """
        Summarize input text. Automatically handles chunking if text exceeds model limits.
        """
        if not text or not text.strip():
            return ""

        # Make sure the model is loaded
        if self.summarizer_pipeline is None:
            self.load_model(progress_callback)

        # Token limits
        # T5-small has max_length limit of 512. BART has 1024.
        # We chunk with safe margins (400 for T5, 800 for BART)
        max_chunk_tokens = 400 if "t5" in self.model_name.lower() else 800
        
        # Tokenize full text to check length
        full_tokens = len(self.tokenizer.tokenize(text))
        
        if full_tokens <= max_chunk_tokens:
            # Summarize directly
            if progress_callback:
                progress_callback("Generating summary...")
            
            # T5 requires the prefix "summarize: "
            input_text = f"summarize: {text}" if "t5" in self.model_name.lower() else text
            
            # Determine suitable min/max lengths based on input length
            # Ensure max_length is not larger than input length
            input_words = len(text.split())
            max_len = min(150, max(30, int(input_words * 0.5)))
            min_len = min(30, max(5, int(input_words * 0.15)))
            
            res = self.summarizer_pipeline(
                input_text, 
                max_length=max_len, 
                min_length=min_len, 
                do_sample=False
            )
            return res[0]['summary_text']
        else:
            # Chunk and summarize recursively or chunk by chunk
            if progress_callback:
                progress_callback(f"Input is large ({full_tokens} tokens). Splitting into chunks...")
            
            chunks = self._chunk_text(text, max_tokens=max_chunk_tokens)
            chunk_summaries = []
            
            for i, chunk in enumerate(chunks):
                if progress_callback:
                    progress_callback(f"Summarizing chunk {i+1} of {len(chunks)}...")
                
                input_chunk = f"summarize: {chunk}" if "t5" in self.model_name.lower() else chunk
                chunk_words = len(chunk.split())
                max_len = min(150, max(30, int(chunk_words * 0.5)))
                min_len = min(30, max(5, int(chunk_words * 0.15)))
                
                res = self.summarizer_pipeline(
                    input_chunk,
                    max_length=max_len,
                    min_length=min_len,
                    do_sample=False
                )
                chunk_summaries.append(res[0]['summary_text'])
                
            if progress_callback:
                progress_callback("Combining chunk summaries...")
            
            combined_summary = " ".join(chunk_summaries)
            
            # If combined summary itself is still too long, do a final compression pass
            combined_tokens = len(self.tokenizer.tokenize(combined_summary))
            if combined_tokens > max_chunk_tokens and len(chunks) > 2:
                if progress_callback:
                    progress_callback("Performing final summarization pass...")
                input_chunk = f"summarize: {combined_summary}" if "t5" in self.model_name.lower() else combined_summary
                res = self.summarizer_pipeline(
                    input_chunk,
                    max_length=150,
                    min_length=50,
                    do_sample=False
                )
                return res[0]['summary_text']
                
            return combined_summary
