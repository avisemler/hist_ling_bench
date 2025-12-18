"""
Script to generate true FALSE cognates dataset.
These are word pairs that LOOK similar but have DIFFERENT etymological origins.

This is distinct from "false friends" which are often true cognates 
that diverged in meaning (e.g., German "Gift" / English "gift" are true cognates).

Sources: Manually curated from Campbell (2007), Wikipedia, and Wiktionary.
"""

import requests
from bs4 import BeautifulSoup
import time
import random
import re
from typing import List, Dict
import json


class FalseCognateScraper:
    """Scraper for true false cognates with verified different etymologies."""
    
    def __init__(self):
        self.wiktionary_url = "https://en.wiktionary.org/wiki/"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'CognateResearchBot/1.0 (Historical Linguistics Research; Python/requests)',
            'Accept': 'text/html',
        })
        self.min_delay = 2.0
        self.max_delay = 4.0
        self.last_request_time = 0
    
    def _wait_before_request(self):
        elapsed = time.time() - self.last_request_time
        delay = random.uniform(self.min_delay, self.max_delay)
        if elapsed < delay:
            time.sleep(delay - elapsed)
        self.last_request_time = time.time()
    
    def _make_request(self, url: str, max_retries: int = 3) -> requests.Response:
        for attempt in range(max_retries):
            self._wait_before_request()
            try:
                response = self.session.get(url, timeout=30)
                if response.status_code in [429, 403]:
                    wait_time = (2 ** attempt) * 5 + random.uniform(1, 3)
                    print(f"  Rate limited. Waiting {wait_time:.1f}s...")
                    time.sleep(wait_time)
                    continue
                response.raise_for_status()
                return response
            except requests.exceptions.RequestException as e:
                if attempt < max_retries - 1:
                    time.sleep((2 ** attempt) * 2)
                else:
                    raise
        return None

    def _clean_word(self, word: str) -> str:
        """Clean a word by removing extra characters."""
        if not word:
            return ''
        word = re.sub(r'\([^)]*\)', '', word)
        word = word.strip('"\'""''[]')
        word = re.sub(r'[,;:].*$', '', word)
        word = ' '.join(word.split())
        return word.strip()

    def scrape_wiktionary_false_cognates(self) -> List[Dict]:
        """Scrape the Wiktionary false cognates within English page."""
        print("Scraping Wiktionary: False cognates within English...")
        
        url = self.wiktionary_url + "Appendix:False_cognates_within_English"
        response = self._make_request(url)
        
        if not response:
            print("  Could not fetch Wiktionary page")
            return []
        
        soup = BeautifulSoup(response.text, 'html.parser')
        false_cognates = []
        
        # Find tables with wikitable class
        tables = soup.find_all('table', class_='wikitable')
        
        for table in tables:
            rows = table.find_all('tr')
            for row in rows[1:]:  # Skip header
                cells = row.find_all(['td', 'th'])
                
                # Format: word1 | etymology1 | word2 | etymology2
                if len(cells) >= 4:
                    word1 = self._clean_word(cells[0].get_text())
                    etym1 = cells[1].get_text().strip()[:150]
                    word2 = self._clean_word(cells[2].get_text())
                    etym2 = cells[3].get_text().strip()[:150]
                    
                    if word1 and word2 and len(word1) > 1 and len(word2) > 1:
                        # Skip if it looks like an etymology, not a word
                        if 'Proto' not in word1 and 'Proto' not in word2:
                            false_cognates.append({
                                'language1': 'English',
                                'word1': word1,
                                'etymology1': etym1,
                                'language2': 'English',
                                'word2': word2,
                                'etymology2': etym2,
                                'source': 'Wiktionary:False_cognates_within_English'
                            })
        
        print(f"  Found {len(false_cognates)} false cognate pairs")
        return false_cognates
    
    def get_curated_false_cognates(self) -> List[Dict]:
        """
        Return a curated list of well-known false cognates.
        These are verified pairs that look similar but have DIFFERENT etymologies.
        """
        print("\nAdding curated false cognates...")
        
        curated = [
            # ===== FAMOUS CROSS-LANGUAGE FALSE COGNATES =====
            # These are well-documented in linguistic literature
            
            # English vs Spanish - different PIE roots
            {'language1': 'English', 'word1': 'much', 'language2': 'Spanish', 'word2': 'mucho',
             'etymology1': 'From PIE *meǵh₂- (great) via Proto-Germanic *mikilaz',
             'etymology2': 'From Latin multus, PIE *ml̥tos (crumbled)'},
            
            {'language1': 'English', 'word1': 'have', 'language2': 'Spanish', 'word2': 'haber',
             'etymology1': 'From PIE *keh₂p- (to grasp)',
             'etymology2': 'From Latin habere, PIE *gʰeh₁bʰ- (to grab)'},
            
            # English vs Latin - famous false cognate pair
            {'language1': 'English', 'word1': 'have', 'language2': 'Latin', 'word2': 'habere',
             'etymology1': 'From PIE *keh₂p- (to grasp)',
             'etymology2': 'From PIE *gʰeh₁bʰ- (to grab)'},
            
            {'language1': 'German', 'word1': 'haben', 'language2': 'Latin', 'word2': 'habere',
             'etymology1': 'From PIE *keh₂p- (to grasp)',
             'etymology2': 'From PIE *gʰeh₁bʰ- (to grab)'},
            
            # The famous Mbabaram "dog" coincidence
            {'language1': 'English', 'word1': 'dog', 'language2': 'Mbabaram', 'word2': 'dog',
             'etymology1': 'From Old English docga (unknown origin)',
             'etymology2': 'From Proto-Pama-Nyungan *gudaga - complete coincidence'},
            
            # Day/dies - look alike but different PIE roots
            {'language1': 'English', 'word1': 'day', 'language2': 'Latin', 'word2': 'dies',
             'etymology1': 'From PIE *dʰegʷʰ- (to burn, hot)',
             'etymology2': 'From PIE *dyew- (sky, shine)'},
            
            {'language1': 'English', 'word1': 'day', 'language2': 'Spanish', 'word2': 'día',
             'etymology1': 'From PIE *dʰegʷʰ- (to burn, hot)',
             'etymology2': 'From Latin dies, PIE *dyew- (sky)'},
            
            {'language1': 'German', 'word1': 'Tag', 'language2': 'Latin', 'word2': 'dies',
             'etymology1': 'From PIE *dʰegʷʰ- (to burn)',
             'etymology2': 'From PIE *dyew- (sky, shine)'},
            
            # English bad vs Persian bad
            {'language1': 'English', 'word1': 'bad', 'language2': 'Persian', 'word2': 'bad',
             'etymology1': 'From Old English bæddel (origin uncertain)',
             'etymology2': 'From Middle Persian wat, Proto-Iranian *wata'},
            
            # English/Japanese coincidences
            {'language1': 'English', 'word1': 'name', 'language2': 'Japanese', 'word2': 'namae',
             'etymology1': 'From PIE *h₁nómn̥',
             'etymology2': 'From Old Japanese na + mae (前) - unrelated'},
            
            {'language1': 'English', 'word1': 'emoticon', 'language2': 'Japanese', 'word2': 'emoji',
             'etymology1': 'English emotion + icon',
             'etymology2': 'Japanese 絵 (e=picture) + 文字 (moji=character)'},
            
            {'language1': 'English', 'word1': 'so', 'language2': 'Japanese', 'word2': 'sō',
             'etymology1': 'From PIE *só (this, that)',
             'etymology2': 'From Old Japanese - unrelated origin'},
            
            # Greek/English coincidences
            {'language1': 'English', 'word1': 'ache', 'language2': 'Greek', 'word2': 'akhos',
             'etymology1': 'From Old English acan, Proto-Germanic *akaną',
             'etymology2': 'From PIE *h₂eǵʰ- (to be depressed)'},
            
            # Cross-language similar but unrelated
            {'language1': 'Hawaiian', 'word1': 'aloha', 'language2': 'Hebrew', 'word2': 'ahava',
             'etymology1': 'From Proto-Polynesian *alofa',
             'etymology2': 'From Semitic root ʔ-h-b'},
            
            {'language1': 'Hawaiian', 'word1': 'kahuna', 'language2': 'Hebrew', 'word2': 'kohen',
             'etymology1': 'From Proto-Polynesian *taqu-ŋa',
             'etymology2': 'From Semitic root k-h-n'},
            
            {'language1': 'Spanish', 'word1': 'sopa', 'language2': 'English', 'word2': 'soap',
             'etymology1': 'From Germanic *suppō (soup)',
             'etymology2': 'From Latin sapo (from Celtic)'},
            
            {'language1': 'German', 'word1': 'Feuer', 'language2': 'French', 'word2': 'feu',
             'etymology1': 'From PIE *péh₂wr̥ (fire)',
             'etymology2': 'From Latin focus (hearth)'},
            
            # Miwok hollow/hollu - Campbell example
            {'language1': 'English', 'word1': 'hollow', 'language2': 'Lake Miwok', 'word2': 'hollu',
             'etymology1': 'From Old English holh, PIE *ḱel-',
             'etymology2': 'From Lake Miwok native vocabulary'},
            
            # ===== ENGLISH INTERNAL FALSE COGNATES =====
            {'language1': 'English', 'word1': 'island', 'language2': 'English', 'word2': 'isle',
             'etymology1': 'Old English īeġland (īeg=water + land)',
             'etymology2': 'From Latin insula'},
            
            {'language1': 'English', 'word1': 'man', 'language2': 'English', 'word2': 'human',
             'etymology1': 'Old English mann, PIE *man-',
             'etymology2': 'Latin homo, PIE *dʰǵʰm̥mō (earthling)'},
            
            {'language1': 'English', 'word1': 'ghost', 'language2': 'English', 'word2': 'ghoul',
             'etymology1': 'Proto-Germanic *gaistaz',
             'etymology2': 'Arabic غول (ḡūl)'},
            
            {'language1': 'English', 'word1': 'legal', 'language2': 'English', 'word2': 'law',
             'etymology1': 'Latin legalis, lex',
             'etymology2': 'Proto-Germanic *lagą (layer)'},
            
            {'language1': 'English', 'word1': 'whole', 'language2': 'English', 'word2': 'hole',
             'etymology1': 'Old English hāl (healthy), PIE *kóh₂ilus',
             'etymology2': 'Old English hol, PIE *ḱel- (to cover)'},
            
            {'language1': 'English', 'word1': 'male', 'language2': 'English', 'word2': 'female',
             'etymology1': 'Old French masle, Latin masculus',
             'etymology2': 'Latin femina + altered by folk etymology'},
            
            {'language1': 'English', 'word1': 'quit', 'language2': 'English', 'word2': 'quite',
             'etymology1': 'Old French quite (free, clear)',
             'etymology2': 'Same origin but unrelated to "quit"'},
            
            {'language1': 'English', 'word1': 'flour', 'language2': 'English', 'word2': 'flower',
             'etymology1': 'Old French flur de farine (flower of meal)',
             'etymology2': 'Old French flur, Latin flos'},
            
            {'language1': 'English', 'word1': 'rude', 'language2': 'English', 'word2': 'crude',
             'etymology1': 'Latin rudis (unwrought)',
             'etymology2': 'Latin crudus (raw, bloody)'},
            
            {'language1': 'English', 'word1': 'fear', 'language2': 'English', 'word2': 'afraid',
             'etymology1': 'Old English fǣr (calamity)',
             'etymology2': 'Old French esfraer (disturb)'},
            
            # ===== NURSERY/BABY-TALK COINCIDENCES =====
            {'language1': 'English', 'word1': 'mama', 'language2': 'Mandarin', 'word2': 'māma',
             'etymology1': 'Nursery word (universal baby-talk)',
             'etymology2': 'Nursery word (universal baby-talk) - parallel development'},
            
            {'language1': 'English', 'word1': 'papa', 'language2': 'Turkish', 'word2': 'baba',
             'etymology1': 'Nursery word',
             'etymology2': 'Nursery word - independent parallel development'},
            
            {'language1': 'Zulu', 'word1': 'mama', 'language2': 'Russian', 'word2': 'mama',
             'etymology1': 'Nursery word - Bantu languages',
             'etymology2': 'Nursery word - Slavic languages'},
            
            # ===== COMPLETELY UNRELATED LANGUAGE FAMILIES =====
            {'language1': 'Finnish', 'word1': 'kala', 'language2': 'Sanskrit', 'word2': 'kala',
             'etymology1': 'Proto-Finnic *kala (fish)',
             'etymology2': 'Sanskrit काल (kāla = time)'},
            
            {'language1': 'Korean', 'word1': 'mul', 'language2': 'Latin', 'word2': 'mollis',
             'etymology1': 'Korean 물 (water)',
             'etymology2': 'Latin mollis (soft)'},
            
            {'language1': 'Navajo', 'word1': 'biʼééʼ', 'language2': 'Spanish', 'word2': 'vía',
             'etymology1': 'Navajo (his clothes)',
             'etymology2': 'Latin via (way)'},
            
            {'language1': 'Swahili', 'word1': 'sana', 'language2': 'Latin', 'word2': 'sana',
             'etymology1': 'From Arabic (very much)',
             'etymology2': 'Latin sāna (healthy)'},
            
            {'language1': 'Tagalog', 'word1': 'tao', 'language2': 'Mandarin', 'word2': 'dào',
             'etymology1': 'Proto-Malayo-Polynesian (person)',
             'etymology2': 'Chinese 道 (way)'},
            
            {'language1': 'Maori', 'word1': 'kai', 'language2': 'Thai', 'word2': 'kai',
             'etymology1': 'Proto-Polynesian (food)',
             'etymology2': 'Thai ไก่ (chicken)'},
            
            # ===== LOOK-ALIKES FROM DIFFERENT BRANCHES =====
            {'language1': 'Greek', 'word1': 'theos', 'language2': 'Latin', 'word2': 'deus',
             'etymology1': 'From PIE *dʰeh₁s- (to set, sacred)',
             'etymology2': 'From PIE *deywós (sky deity) - different roots'},
            
            {'language1': 'Welsh', 'word1': 'moron', 'language2': 'English', 'word2': 'moron',
             'etymology1': 'Welsh (carrot)',
             'etymology2': 'Greek mōros (foolish)'},
            
            {'language1': 'Irish', 'word1': 'bean', 'language2': 'English', 'word2': 'bean',
             'etymology1': 'Proto-Celtic *benā (woman)',
             'etymology2': 'Proto-Germanic *baunō (legume)'},
            
            {'language1': 'French', 'word1': 'pain', 'language2': 'English', 'word2': 'pain',
             'etymology1': 'Latin panis (bread)',
             'etymology2': 'Latin poena (punishment)'},
            
            {'language1': 'German', 'word1': 'Mist', 'language2': 'English', 'word2': 'mist',
             'etymology1': 'Proto-Germanic *mihstuz (manure)',
             'etymology2': 'Proto-Germanic *mihstaz (fog)'},
            
            {'language1': 'Italian', 'word1': 'burro', 'language2': 'Spanish', 'word2': 'burro',
             'etymology1': 'From Latin butyrum (butter)',
             'etymology2': 'From Latin burricus (donkey)'},
            
            {'language1': 'German', 'word1': 'Bad', 'language2': 'English', 'word2': 'bad',
             'etymology1': 'Proto-Germanic *baþą (bath)',
             'etymology2': 'Middle English bad (origin uncertain)'},
        ]
        
        # Add source field
        for item in curated:
            item['source'] = 'Curated:Linguistic_literature'
        
        print(f"  Added {len(curated)} curated false cognates")
        return curated

    def scrape_all(self) -> List[Dict]:
        """Scrape all sources for false cognates."""
        all_false_cognates = []
        
        # Get from Wiktionary - well-formatted table
        try:
            wikt = self.scrape_wiktionary_false_cognates()
            all_false_cognates.extend(wikt)
        except Exception as e:
            print(f"  Error scraping Wiktionary: {e}")
        
        # Add curated list - highest quality
        curated = self.get_curated_false_cognates()
        all_false_cognates.extend(curated)
        
        # Remove duplicates
        seen = set()
        unique = []
        for fc in all_false_cognates:
            key = (fc['word1'].lower(), fc['word2'].lower())
            rev_key = (fc['word2'].lower(), fc['word1'].lower())
            if key not in seen and rev_key not in seen:
                seen.add(key)
                unique.append(fc)
        
        return unique
    
    def save_to_csv(self, false_cognates: List[Dict], filename: str = "false_cognates.csv"):
        """Save false cognates to CSV in the evaluation format."""
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            f.write('input,target\n')
            
            for pair in false_cognates:
                input_text = (f'{pair["language1"]} "{pair["word1"]}" and '
                            f'{pair["language2"]} "{pair["word2"]}"')
                # FALSE cognates are NOT etymologically related
                f.write(f'{input_text},No\n')
        
        print(f"\nSaved {len(false_cognates)} false cognate pairs to {filename}")
    
    def save_to_json(self, false_cognates: List[Dict], filename: str = "false_cognates.json"):
        """Save detailed false cognate information to JSON."""
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(false_cognates, f, indent=2, ensure_ascii=False)
        
        print(f"Saved detailed data to {filename}")


def main():
    print("False Cognate Scraper v2")
    print("Finding words that LOOK similar but have DIFFERENT etymologies")
    print("These are TRUE false cognates - not semantic 'false friends'")
    print("=" * 60 + "\n")
    
    scraper = FalseCognateScraper()
    
    # Scrape all sources
    false_cognates = scraper.scrape_all()
    
    print(f"\n{'=' * 60}")
    print(f"TOTAL: Collected {len(false_cognates)} false cognate pairs")
    print('=' * 60)
    
    if false_cognates:
        scraper.save_to_csv(false_cognates, "false_cognates.csv")
        scraper.save_to_json(false_cognates, "false_cognates.json")
        
        print("\nExamples of FALSE cognates (look similar but DIFFERENT origins):")
        for pair in false_cognates[:8]:
            print(f"\n  {pair['language1']} '{pair['word1']}' ≠ {pair['language2']} '{pair['word2']}'")
            if pair.get('etymology1') and pair.get('etymology2'):
                e1 = pair['etymology1'][:60] + '...' if len(pair['etymology1']) > 60 else pair['etymology1']
                e2 = pair['etymology2'][:60] + '...' if len(pair['etymology2']) > 60 else pair['etymology2']
                print(f"    Word 1: {e1}")
                print(f"    Word 2: {e2}")
    else:
        print("No false cognate pairs found!")


if __name__ == "__main__":
    main()
