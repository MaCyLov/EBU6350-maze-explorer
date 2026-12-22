from PIL import Image
from tools.check_outputs import main, TIME


def test_valid_and_broken_outputs(tmp_path):
    (tmp_path / "wallmap.csv").write_text((",".join(["15"] * 15) + "\n") * 15)
    pose = tmp_path / "pose_log.csv"
    pose.write_text("".join(f"{i},0,0,0\n" for i in range(10)))
    (tmp_path / "signs_found.csv").write_text("number,score,row,col,side,time\n0,0.8,1,1,N,1\n")
    (tmp_path / "signs").mkdir()
    Image.new("RGB", (8, 8)).save(tmp_path / "signs/sign_0.png")
    (tmp_path / "confidence_log.csv").write_text("time,confidence,dx,dy,dheading\n")
    (tmp_path / "exploration_times.csv").write_text(TIME + "\n0,0,0,0,1,1\n")
    assert main(tmp_path) == 0
    with pose.open("a") as out:
        out.write("9,0,0,0\n")
    assert main(tmp_path) == 1
