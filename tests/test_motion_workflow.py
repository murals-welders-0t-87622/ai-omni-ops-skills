import json
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]

class MotionContract(unittest.TestCase):
    def test_routes_and_sound(self):
        nodes={row['id']:row for row in json.loads((ROOT/'registry/skill-nodes.json').read_text(encoding='utf8'))['nodes']}
        for key in ['creative-production-router','dynamic-video-craft','douyin-dh-dynamic-video','douyin-mg-voiceover-animation-video','douyin-realshoot-ai-edit','03-创作/制作方案/video-skill-routing','03-创作/画布交付与资产结构']:
            body=(ROOT/'skills'/nodes['douyin-operations/'+key]['path']).read_text(encoding='utf8')
            for term in ['MG','Codex','Claude','Gemini','WorkBuddy','豆包工作','千问办公','motion_catalog','video_project_motion','配乐','音效','无需重复确认肖像']:
                self.assertIn(term,body,key)
            if '画布交付' in key:
                for term in ['import_local_material_files','video_project_canvas_import_asset','video_project_timeline','initialSpec','previewHash','用户在画布确认','recover','preflight','canRender','approved=false','replan','原声','reviewRequested','adjustments','信息卡']:
                    self.assertIn(term,body,key)
