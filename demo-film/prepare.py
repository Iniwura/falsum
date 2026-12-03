import json, pathlib, subprocess, sys
root=pathlib.Path(__file__).resolve().parent
source=pathlib.Path(sys.argv[1])
capture=json.loads((source.parent/"capture-manifest.json").read_text())
assert capture["source_commit"]=="fb4f42a1565ffd1e2148cdfb11e460dab717b37d"
assert [e["verdict"] for e in capture["events"] if "verdict" in e]==["CONTRADICTED","SUPPORTED","ABSTAIN","ABSTAIN","CONTRADICTED"]
# Timing derived from the timestamped recording manifest. Preserve the entire actual interaction.
shots=[("01",0,8.35,15),("02",8.35,11.6,10),("03",11.6,14.75,10),("04",14.75,17.9,10),("05",17.9,21.1,10),("06",21.1,24.75,8),("07",24.75,34.05,13),("08",34.05,59.7,30)]
out=root/"public"/"shots"
out.mkdir(parents=True,exist_ok=True)
for name,start,end,length in shots:
    # Slow short evidence interactions only enough to make them readable, then hold the actual final frame.
    slow=min(1.6,length/(end-start))
    subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-ss",str(start),"-i",str(source),"-vf",f"trim=duration={end-start},setpts={slow}*(PTS-STARTPTS),fps=24,tpad=stop_mode=clone:stop_duration={length},scale=1920:1080","-an","-c:v","libx264","-preset","fast","-crf","17","-pix_fmt","yuv420p","-t",str(length),str(out/(name+".mp4"))],check=True)
a=json.loads(pathlib.Path(sys.argv[2]).read_text())["aggregate"]
record={"checks":f"{a['falsum_quality_checks_passed']}/{a['falsum_quality_checks_total']}","actions":f"{a['falsum_block_or_remediate']}/6","holds":f"{a['falsum_hold_for_review']}/6"}
(root/"src"/"generated.ts").write_text("export const audit = "+json.dumps(record)+";\n")
