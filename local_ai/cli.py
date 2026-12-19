"""CLI entry point sharing the Android roadmap core."""
import argparse,json
from .roadmap import generate_roadmap

def main():
    parser=argparse.ArgumentParser(description="Hunter System local AI roadmap generator")
    parser.add_argument("goal",nargs="+")
    args=parser.parse_args(); result=generate_roadmap(" ".join(args.goal))
    if not result["web_results_used"]: print("NOTICE: No web results were used; general knowledge only.\n")
    if result["phases"]: print(json.dumps({k:v for k,v in result.items() if k!="raw_text"},indent=2,ensure_ascii=False))
    else: print(result["raw_text"] or result["summary"])

if __name__=="__main__": main()
