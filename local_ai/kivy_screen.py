"""Embeddable Kivy screen. UI depends only on roadmap.generate_roadmap."""
from threading import Thread
from kivy.clock import Clock
from kivy.lang import Builder
from kivy.properties import StringProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.screenmanager import Screen
from .roadmap import generate_roadmap

Builder.load_string("""
<RoadmapScreen>:
    BoxLayout:
        orientation: "vertical"
        padding: "14dp"
        spacing: "10dp"
        TextInput:
            id: goal
            hint_text: "What do you want to achieve?"
            multiline: False
            size_hint_y: None
            height: "48dp"
        Button:
            text: "Generate roadmap"
            size_hint_y: None
            height: "48dp"
            on_release: root.start_generation(goal.text)
        Label:
            id: status
            text: root.status_text
            size_hint_y: None
            height: "30dp"
        ScrollView:
            do_scroll_x: False
            Label:
                id: output
                text: root.output_text
                size_hint_y: None
                height: self.texture_size[1] + dp(24)
                text_size: self.width, None
                halign: "left"
                valign: "top"
""")

class RoadmapScreen(Screen):
    status_text=StringProperty("Ready")
    output_text=StringProperty("Enter a goal to create a roadmap.")

    def start_generation(self,goal: str):
        if not goal.strip():
            self.status_text="Enter a goal first."
            return
        self.status_text="Searching and generating on this device…"
        self.output_text=""
        Thread(target=self._worker,args=(goal.strip(),),daemon=True).start()

    def _worker(self,goal: str):
        pieces=[]
        def token(value):
            pieces.append(value)
            preview="".join(pieces)
            Clock.schedule_once(lambda _dt: setattr(self,"output_text",preview),0)
        try:
            result=generate_roadmap(goal,on_token=token)
            Clock.schedule_once(lambda _dt:self._finish(result),0)
        except Exception as exc:
            Clock.schedule_once(lambda _dt:self._fail(str(exc)),0)

    def _finish(self,result):
        if not result.get("web_results_used"):
            self.status_text="No web results used; general knowledge only."
        else:
            self.status_text="Roadmap ready."
        if result.get("phases"):
            lines=[result["goal"],"",result["summary"],""]
            for i,phase in enumerate(result["phases"],1):
                lines += [f"{i}. {phase['title']} ({phase['duration']})"]
                lines += [f"  • {step}" for step in phase["steps"]]
                lines += [f"  QUEST: {phase['quest']}",""]
            if result.get("sources"): lines += ["Sources:"]+result["sources"]
            self.output_text="\n".join(lines)
        else:
            self.output_text=result.get("raw_text") or result.get("summary","No response.")

    def _fail(self,message):
        self.status_text="Generation failed"
        self.output_text=message
