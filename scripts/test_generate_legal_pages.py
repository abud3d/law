import json, tempfile, unittest
from pathlib import Path
from generate_legal_pages import render

class ArticleGeneratorTests(unittest.TestCase):
    def record(self):
        return {"system_slug":"evidence","system_name":"نظام الإثبات","article_number":"المادة الأولى","title":"المادة الأولى","slug":"article-1","official_text":"نص المادة\nفقرة ثانية","official_source_url":"https://laws.boe.gov.sa/example","source_authority":"هيئة الخبراء بمجلس الوزراء","last_verified":"2026-12-26","verification_status":"published"}
    def test_render_has_unique_metadata_and_source(self):
        page=render(self.record(),"https://hissah.sa")
        self.assertIn('rel="canonical"',page)
        self.assertIn("المصدر:",page)
        self.assertIn("نص المادة",page)
    def test_rejects_invalid_slug(self):
        item=self.record();item["slug"]="../bad"
        with self.assertRaises(ValueError): render(item,"https://hissah.sa")
    def test_requires_source_and_text(self):
        item=self.record();item["official_text"]=""
        with self.assertRaises(ValueError): render(item,"https://hissah.sa")

if __name__ == "__main__": unittest.main()
