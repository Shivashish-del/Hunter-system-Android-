import unittest,json
from local_ai.roadmap import _extract_json,validate_roadmap,build_prompt

class RoadmapTests(unittest.TestCase):
    def setUp(self):
        self.data={"goal":"Learn Python","summary":"Learn fundamentals and build projects.","phases":[{"title":f"Phase {i}","duration":"2 weeks","steps":["Read","Practice","Build"],"quest":"Practice 20 minutes each day."} for i in range(3)],"sources":[]}
    def test_extract_surrounding_text(self):
        self.assertEqual(_extract_json("intro "+json.dumps(self.data)+" outro")["goal"],"Learn Python")
    def test_valid_schema(self): self.assertEqual(len(validate_roadmap(self.data,"Learn Python")["phases"]),3)
    def test_rejects_too_few_phases(self):
        self.data["phases"]=self.data["phases"][:2]
        with self.assertRaises(ValueError): validate_roadmap(self.data,"Learn Python")
    def test_no_web_prompt(self): self.assertIn("general knowledge only",build_prompt("Learn Python",[]))

if __name__=="__main__": unittest.main()
