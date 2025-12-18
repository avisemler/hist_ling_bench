"""
Script to scrape Wiktionary for true cognate pairs.
Finds reconstructed ancestor words and extracts descendant pairs.

Respects Wiktionary's robot policy: https://w.wiki/4wJS
"""

import requests
from bs4 import BeautifulSoup
import time
import random
import re
from typing import List, Tuple, Dict, Set
import json
from urllib.parse import quote


class WiktionaryCognateScraper:
    def __init__(self):
        self.base_url = "https://en.wiktionary.org/wiki/"
        self.api_url = "https://en.wiktionary.org/w/api.php"
        self.session = requests.Session()
        # Use a proper descriptive User-Agent as required by Wikimedia policy
        self.session.headers.update({
            'User-Agent': 'CognateResearchBot/1.0 (Historical Linguistics Research; Python/requests; Contact: research@example.com)',
            'Accept': 'application/json',
            'Accept-Encoding': 'gzip, deflate'
        })
        # Minimum delay between requests (in seconds) - be respectful
        self.min_delay = 2.0
        self.max_delay = 4.0
        self.last_request_time = 0
        
    def _wait_before_request(self):
        """Ensure we wait enough time between requests."""
        elapsed = time.time() - self.last_request_time
        delay = random.uniform(self.min_delay, self.max_delay)
        if elapsed < delay:
            sleep_time = delay - elapsed
            print(f"  (waiting {sleep_time:.1f}s to respect rate limits...)")
            time.sleep(sleep_time)
        self.last_request_time = time.time()
    
    def _make_request(self, url: str, params: dict = None, max_retries: int = 3) -> requests.Response:
        """Make a request with retry logic and exponential backoff."""
        for attempt in range(max_retries):
            self._wait_before_request()
            try:
                if params:
                    response = self.session.get(url, params=params, timeout=30)
                else:
                    response = self.session.get(url, timeout=30)
                
                if response.status_code == 429 or response.status_code == 403:
                    # Rate limited - wait longer and retry
                    wait_time = (2 ** attempt) * 5 + random.uniform(1, 3)
                    print(f"  Rate limited (attempt {attempt+1}/{max_retries}). Waiting {wait_time:.1f}s...")
                    time.sleep(wait_time)
                    continue
                    
                response.raise_for_status()
                return response
                
            except requests.exceptions.RequestException as e:
                if attempt < max_retries - 1:
                    wait_time = (2 ** attempt) * 2 + random.uniform(1, 2)
                    print(f"  Request failed (attempt {attempt+1}/{max_retries}): {e}. Retrying in {wait_time:.1f}s...")
                    time.sleep(wait_time)
                else:
                    raise
        return None
        
    def search_reconstructed_words(self, proto_language: str, limit: int = 50, randomize: bool = True) -> List[str]:
        """
        Search for reconstructed words in a proto-language.
        
        Args:
            proto_language: e.g., "Proto-Indo-European", "Proto-Germanic"
            limit: Maximum number of pages to retrieve
            randomize: If True, fetch more entries and randomly sample from them
        """
        print(f"Searching for {proto_language} reconstructed words...")
        
        # To get random entries, we'll use random starting points
        # by using 'cmstartsortkeyprefix' with random letters
        all_pages = []
        
        if randomize:
            # Use random starting letters to get diverse entries
            # Include common starting characters for reconstructed words
            start_chars = list('abcdefghijklmnoprstuwƀǵǰḱḗ')
            random.shuffle(start_chars)
            # Take a subset of starting characters
            selected_chars = start_chars[:min(8, len(start_chars))]
            
            for char in selected_chars:
                params = {
                    'action': 'query',
                    'format': 'json',
                    'list': 'categorymembers',
                    'cmtitle': f'Category:{proto_language}_lemmas',
                    'cmlimit': 10,  # Get 10 per letter
                    'cmnamespace': 118,  # Reconstruction namespace
                    'cmstartsortkeyprefix': char
                }
                
                try:
                    response = self._make_request(self.api_url, params=params)
                    if response:
                        data = response.json()
                        if 'query' in data and 'categorymembers' in data['query']:
                            for member in data['query']['categorymembers']:
                                all_pages.append(member['title'])
                except Exception as e:
                    print(f"  Error fetching entries starting with '{char}': {e}")
                    continue
            
            # Shuffle and limit
            random.shuffle(all_pages)
            pages = all_pages[:limit]
        else:
            # Original behavior - just get first N entries
            params = {
                'action': 'query',
                'format': 'json',
                'list': 'categorymembers',
                'cmtitle': f'Category:{proto_language}_lemmas',
                'cmlimit': min(limit, 20),
                'cmnamespace': 118
            }
            
            try:
                response = self._make_request(self.api_url, params=params)
                if not response:
                    return []
                    
                data = response.json()
                
                pages = []
                if 'query' in data and 'categorymembers' in data['query']:
                    for member in data['query']['categorymembers']:
                        pages.append(member['title'])
            except Exception as e:
                print(f"Error searching: {e}")
                return []
        
        print(f"Found {len(pages)} reconstructed words (from {len(all_pages)} total fetched)")
        return pages
    
    def get_page_content(self, page_title: str) -> str:
        """Fetch the HTML content of a Wiktionary page."""
        try:
            url = self.base_url + quote(page_title.replace(' ', '_'))
            response = self._make_request(url)
            if response:
                return response.text
            return ""
        except Exception as e:
            print(f"Error fetching {page_title}: {e}")
            return ""
    
    def extract_descendants(self, page_title: str, html_content: str) -> List[Dict[str, str]]:
        """
        Extract descendant words from a reconstruction page.
        
        Returns:
            List of dicts with 'language', 'word', and 'meaning' keys
        """
        soup = BeautifulSoup(html_content, 'html.parser')
        descendants = []
        
        # Find the content div
        content = soup.find('div', class_='mw-parser-output')
        if not content:
            return []
        
        # Look for Descendants header (can be h3, h4, or h5 with id="Descendants")
        descendants_header = None
        for tag in ['h4', 'h3', 'h5']:
            descendants_header = content.find(tag, id='Descendants')
            if descendants_header:
                break
        
        if not descendants_header:
            # Also try finding by text content
            for header in content.find_all(['h3', 'h4', 'h5']):
                if header.get_text().strip() == 'Descendants':
                    descendants_header = header
                    break
        
        if not descendants_header:
            return []
        
        # Find the UL that follows (may not be immediate sibling)
        next_ul = descendants_header.find_next('ul')
        if not next_ul:
            return []
        
        # Check that this UL is before the next section header
        next_header = descendants_header.find_next(['h2', 'h3', 'h4', 'h5'])
        if next_header:
            # Make sure the UL comes before the next header in the document
            # Compare their positions
            ul_pos = str(soup).find(str(next_ul)[:100])
            header_pos = str(soup).find(str(next_header)[:100])
            if ul_pos > header_pos:
                return []  # UL is after next section
        
        # Parse all list items (including nested ones)
        all_items = next_ul.find_all('li', recursive=True)
        for li in all_items:
            descendant_info = self._parse_descendant_item(li)
            if descendant_info:
                descendants.append(descendant_info)
        
        # Remove duplicates (same language + word)
        seen = set()
        unique_descendants = []
        for d in descendants:
            key = (d['language'], d['word'])
            if key not in seen:
                seen.add(key)
                unique_descendants.append(d)
        
        return unique_descendants
    
    def _parse_descendant_item(self, li_element) -> Dict[str, str]:
        """Parse a single descendant list item."""
        # Get the first-level text of this list item (not nested items)
        text_parts = []
        for child in li_element.children:
            if hasattr(child, 'name') and child.name in ['ul', 'ol']:
                continue  # Skip nested lists
            if hasattr(child, 'get_text'):
                text_parts.append(child.get_text())
            else:
                text_parts.append(str(child))
        
        text = ' '.join(text_parts).strip()
        # Clean up multiple spaces
        text = re.sub(r'\s+', ' ', text)
        
        # Skip if this is a proto-language (contains "Proto-")
        if 'Proto-' in text:
            return None
        
        # Skip entries that are just cross-references
        if 'see there for further descendants' in text.lower():
            return None
        
        # Try to extract language and word using link structure first (more reliable)
        links = li_element.find_all('a')
        
        language = None
        word = None
        
        # Pattern: "Language: word (transliteration)" or "Language: word"
        # Try regex first for more control
        match = re.match(r'^→?\s*([A-Za-z][A-Za-z\s]*?):\s*(.+?)(?:\s*[\(]|$)', text)
        if match:
            language = match.group(1).strip()
            word_part = match.group(2).strip()
            # The word might be in a non-Latin script followed by transliteration
            # Try to get just the first word/token
            word = word_part.split()[0] if word_part else None
        
        # If regex didn't work, try link-based extraction
        if not language or not word:
            if len(links) >= 1:
                # First link text often contains the word
                first_link = links[0].get_text().strip()
                # Try to get language from text before the link
                text_before = text.split(first_link)[0] if first_link in text else ""
                lang_match = re.match(r'^→?\s*([A-Za-z][A-Za-z\s]*?):\s*$', text_before)
                if lang_match:
                    language = lang_match.group(1).strip()
                    word = first_link
                elif ':' in text:
                    # Fallback: split on colon
                    parts = text.split(':', 1)
                    language = parts[0].strip().lstrip('→ ')
                    if len(parts) > 1 and links:
                        word = links[0].get_text().strip()
        
        if not language or not word:
            return None
        
        # Clean up the word (remove parenthetical info, quotes, etc.)
        word = re.sub(r'\s*[\(""].*$', '', word).strip()
        word = word.strip('"\'*→←‎')  # Also strip Unicode markers
        word = re.sub(r'[,;].*$', '', word).strip()
        word = word.strip()
        
        # Skip if word looks like a reconstruction or is too short
        if not word or len(word) < 1 or '*' in word:
            return None
        
        # Skip if language doesn't look like a real language name
        if not language or len(language) < 3 or ':' in language:
            return None
        
        # Clean up language name
        language = language.strip('→ ')
            
        # Accepted languages - includes modern languages and well-attested ancient ones
        # Modern languages
        modern_languages = {
            'English', 'German', 'Dutch', 'Swedish', 'Norwegian', 'Danish', 
            'Icelandic', 'French', 'Spanish', 'Portuguese', 'Italian', 
            'Romanian', 'Russian', 'Polish', 'Czech', 'Slovak', 'Ukrainian',
            'Irish', 'Welsh', 'Scottish Gaelic', 'Breton', 'Greek', 'Hindi',
            'Persian', 'Lithuanian', 'Latvian', 'Armenian', 'Albanian',
            'Scots', 'Yiddish', 'Afrikaans', 'Luxembourgish', 'Faroese',
            'Norwegian Bokmål', 'Norwegian Nynorsk', 'Catalan', 'Galician',
            'Serbo-Croatian', 'Bulgarian', 'Slovenian', 'Belarusian',
            'Kurdish', 'Pashto', 'Bengali', 'Nepali', 'Marathi', 'Gujarati',
            'Punjabi', 'Urdu', 'Sinhala'
        }
        
        # Well-attested ancient/classical languages (good for PIE descendants)
        classical_languages = {
            'Latin', 'Ancient Greek', 'Sanskrit', 'Avestan', 
            'Gothic', 'Tocharian A', 'Tocharian B',
            'Old Church Slavonic', 'Old Irish', 'Old Norse',
            'Hittite', 'Luwian', 'Lycian', 'Phrygian', 'Mysian',
            'Old Persian', 'Old English', 'Old High German'
        }
        
        all_accepted = modern_languages | classical_languages
        
        if language not in all_accepted:
            return None
        
        return {
            'language': language,
            'word': word,
            'original_text': text.strip()[:100]
        }
    
    def scrape_cognate_pairs(self, proto_languages: List[str], 
                            num_words_per_language: int = 20,
                            min_descendants: int = 2) -> List[Dict]:
        """
        Scrape cognate pairs from multiple proto-languages.
        
        Args:
            proto_languages: List of proto-language names
            num_words_per_language: Number of reconstructed words to check per language
            min_descendants: Minimum number of descendants needed
            
        Returns:
            List of cognate pair dictionaries
        """
        all_cognate_pairs = []
        
        for proto_lang in proto_languages:
            print(f"\n{'='*60}")
            print(f"Processing {proto_lang}")
            print('='*60)
            
            # Search for reconstructed words
            reconstructed_words = self.search_reconstructed_words(
                proto_lang, 
                limit=num_words_per_language
            )
            
            for i, page_title in enumerate(reconstructed_words[:num_words_per_language]):
                print(f"\n[{i+1}/{min(len(reconstructed_words), num_words_per_language)}] {page_title}")
                
                # Fetch page content
                html_content = self.get_page_content(page_title)
                if not html_content:
                    continue
                
                # Extract descendants
                descendants = self.extract_descendants(page_title, html_content)
                print(f"  Found {len(descendants)} descendants")
                
                # Create ONE cognate pair per proto-word for IID samples
                # This ensures statistical independence between samples
                if len(descendants) >= min_descendants:
                    # Randomly select two different descendants
                    sampled = random.sample(descendants, 2)
                    pair = {
                        'proto_word': page_title,
                        'proto_language': proto_lang,
                        'word1_language': sampled[0]['language'],
                        'word1': sampled[0]['word'],
                        'word2_language': sampled[1]['language'],
                        'word2': sampled[1]['word'],
                        'is_cognate': True
                    }
                    all_cognate_pairs.append(pair)
                    print(f"  ✓ {sampled[0]['language']} '{sampled[0]['word']}' ↔ "
                          f"{sampled[1]['language']} '{sampled[1]['word']}'")
                
                # Delay is now handled by _make_request, but add small extra delay between pages
                time.sleep(0.5)
        
        return all_cognate_pairs
    
    def load_existing_pairs(self, filename: str = "scraped_cognates.csv") -> set:
        """Load existing pairs from CSV to avoid duplicates."""
        existing = set()
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                next(f)  # Skip header
                for line in f:
                    line = line.strip()
                    if line:
                        # Extract the input part (before the comma and target)
                        existing.add(line.rsplit(',', 1)[0])
        except FileNotFoundError:
            pass
        return existing
    
    def save_to_csv(self, cognate_pairs: List[Dict], filename: str = "scraped_cognates.csv"):
        """Append cognate pairs to CSV file, avoiding duplicates."""
        import os
        
        # Load existing pairs to avoid duplicates
        existing_pairs = self.load_existing_pairs(filename)
        
        # Filter out duplicates (check both orderings)
        new_pairs = []
        for pair in cognate_pairs:
            input_text = (f'{pair["word1_language"]} "{pair["word1"]}" and '
                         f'{pair["word2_language"]} "{pair["word2"]}"')
            input_text_rev = (f'{pair["word2_language"]} "{pair["word2"]}" and '
                             f'{pair["word1_language"]} "{pair["word1"]}"')
            
            if input_text not in existing_pairs and input_text_rev not in existing_pairs:
                new_pairs.append(pair)
                existing_pairs.add(input_text)  # Track to avoid dups within this batch
        
        if not new_pairs:
            print(f"\nNo new pairs to add (all {len(cognate_pairs)} were duplicates)")
            return
        
        # Check if file exists (to determine if we need header)
        file_exists = os.path.exists(filename) and os.path.getsize(filename) > 0
        
        # Append to file
        with open(filename, 'a', newline='', encoding='utf-8') as f:
            if not file_exists:
                f.write('input,target\n')
            
            for pair in new_pairs:
                input_text = (f'{pair["word1_language"]} "{pair["word1"]}" and '
                            f'{pair["word2_language"]} "{pair["word2"]}"')
                f.write(f'{input_text},Yes\n')
        
        print(f"\nAppended {len(new_pairs)} new cognate pairs to {filename}")
        print(f"  (Skipped {len(cognate_pairs) - len(new_pairs)} duplicates)")
        print(f"  Total pairs in file: {len(existing_pairs)}")
    
    def save_to_json(self, cognate_pairs: List[Dict], filename: str = "scraped_cognates.json"):
        """Append detailed cognate pair information to JSON."""
        import os
        
        # Load existing data
        existing_data = []
        if os.path.exists(filename):
            try:
                with open(filename, 'r', encoding='utf-8') as f:
                    existing_data = json.load(f)
            except (json.JSONDecodeError, FileNotFoundError):
                existing_data = []
        
        # Create set of existing proto_words to track what we have
        existing_proto_words = {item.get('proto_word') for item in existing_data}
        
        # Add only new entries
        new_entries = [p for p in cognate_pairs if p.get('proto_word') not in existing_proto_words]
        existing_data.extend(new_entries)
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(existing_data, f, indent=2, ensure_ascii=False)
        
        print(f"Saved detailed data to {filename} ({len(existing_data)} total entries)")


def main():
    print("Wiktionary Cognate Scraper")
    print("Respecting rate limits - this will take some time...")
    print("="*60 + "\n")
    
    scraper = WiktionaryCognateScraper()
    
    # Proto-languages to search
    proto_languages = [
        "Proto-Germanic",
        "Proto-Indo-European",
        # Uncomment below to add more languages:
        # "Proto-Slavic",
        # "Proto-Celtic",
        # "Proto-Italic"
    ]
    
    # Scrape cognate pairs - use small numbers to respect rate limits
    cognate_pairs = scraper.scrape_cognate_pairs(
        proto_languages=proto_languages,
        num_words_per_language=10,  # Keep this small to avoid rate limits
        min_descendants=2
    )
    
    print(f"\n{'='*60}")
    print(f"TOTAL: Collected {len(cognate_pairs)} cognate pairs")
    print('='*60)
    
    # Save results
    if cognate_pairs:
        scraper.save_to_csv(cognate_pairs, "scraped_cognates.csv")
        scraper.save_to_json(cognate_pairs, "scraped_cognates.json")
    else:
        print("No cognate pairs found!")


if __name__ == "__main__":
    main()
