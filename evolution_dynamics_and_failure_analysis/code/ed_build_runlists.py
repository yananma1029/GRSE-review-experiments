"""Build runs_003a.tsv / runs_rohpc.tsv (run lists for ed_extract.py). Sources: earlier audit inventories,
the transition specs (spec3/specR) and run names verified against the paper provenance log."""
import collections, csv, json, os

BASE = "/rodata/mi2c/banerjeei/m350052/GRSE-review-experiments/"
E = BASE + "edit_effectiveness_audit_20261224/"
S = BASE + "paired_significance_tests_20261222/transitions_20261221/inputs/"
A3 = "/media/Datacenter_storage/yanan/GRPOskill/experiments/"
R = "/rodata/mi2c/banerjeei/m350052/grse_p1_bundle/experiments/"
TASK = {"c1": "multi-hop", "c2": "temporal", "c3": "open-domain", "c4": "single-hop"}
rows = []


def add(label, setting, task, actor, family, d, role="table"):
    rows.append(dict(label=label, setting=setting, task=task, actor=actor, family=family, run_dir=d, role=role))


for r in csv.DictReader(open(E + "inventory.csv")):
    s = r["label"].split("/")
    add(r["label"], s[3], TASK[s[2]], "qwen", "grse" if s[3] == "grse" else "mask", r["run_dir"])
for r in csv.DictReader(open(E + "ablation_audit/inventory.csv")):
    if r["setting"] in ("g1", "indep"):
        s = r["label"].split("/")
        add(r["label"], s[3], TASK[s[2]], "qwen", "grse", r["run_dir"])
# w/o structure (old method "grpo"); table = s42 + the 10-12 s43/s44 runs (reproduce Table ablation_percat)
wo = {"c1": ["grpo_locomo_cat1_20261003_173400_98c21179", "grpo_locomo_cat1_s43_20261012_093404_bfe2f519", "grpo_locomo_cat1_s44_20261012_093510_0d24f748"],
      "c2": ["grpo_locomo_cat2_20261003_231005_1230b239", "grpo_locomo_cat2_s43_20261012_150522_df3b8518", "grpo_locomo_cat2_s44_20261012_153249_da3e8954"],
      "c4": ["grpo_locomo_cat4_20261004_054436_fe2472a9", "grpo_locomo_cat4_s43_20261012_213024_6f25a344", "grpo_locomo_cat4_s44_20261012_221245_e6f2a7d6"]}
old = {"c1": ["grpo_locomo_cat1_s43_20261006_200340_40120bce", "grpo_locomo_cat1_s44_20261008_032443_ef7a99f2"],
       "c2": ["grpo_locomo_cat2_s43_20261007_011703_293c39b9", "grpo_locomo_cat2_s44_20261008_083253_cd591f00"],
       "c4": ["grpo_locomo_cat4_s43_20261007_070035_92770861", "grpo_locomo_cat4_s44_20261008_141412_47f23c34"]}
for c in wo:
    for sd, d in zip(["s42", "s43", "s44"], wo[c]):
        add(f"lc/qwen/{c}/wo/{sd}", "wo", TASK[c], "qwen", "grse", A3 + "grpo/runs/" + d)
    for sd, d in zip(["s43", "s44"], old[c]):
        add(f"lc/qwen/{c}/wo_superseded/{sd}", "wo", TASK[c], "qwen", "grse", A3 + "grpo/runs/" + d, "superseded (not in table)")
for spec in ("spec3.json", "specR.json"):
    for e in json.load(open(S + spec)):
        lab, d = e[0], e[2]
        if lab.startswith("lc/") and "/empty/" not in lab and not lab.startswith("lc/qwen/c1") \
                and not lab.startswith("lc/qwen/c2") and not lab.startswith("lc/qwen/c4"):
            s = lab.split("/")
            add(lab, s[3], TASK[s[2]], s[1], "grse" if s[3] == "grse" else "mask", d)
G = R + "grpo/runs/"


def find(prefix, root=G):
    m = sorted(x for x in os.listdir(root) if x.startswith(prefix + "_2026"))
    assert len(m) == 1, (prefix, m)
    return root + m[0]


for st, pre in [("g1", "grpo_rebuttal_cat3_short_g1"), ("indep", "grpo_rebuttal_cat3_indep"), ("wo", "grpo_rebuttal_cat3_short_wo")]:
    for sd in ["s42", "s43", "s44"]:
        add(f"lc/qwen/c3/{st}/{sd}", st, "open-domain", "qwen", "grse", find(f"{pre}_{sd}"))
for sd in ["s42", "s43", "s44"]:
    add(f"lc/qwen/c3/grse_rerun/{sd}", "grse", "open-domain", "qwen", "grse", find(f"grpo_rebuttal_cat3_short_rerun_{sd}"), "user-requested repeat (not in table)")
H = A3 + "grpo/runs/"
for i, d in enumerate(["grpo_hotpotqa_structured_20260929_163732_55ab0aec", "grpo_hotpotqa_structured_s43_20261010_125958_e8dfa464", "grpo_hotpotqa_structured_s44_20261010_181404_91ba93b7"]):
    add(f"hp/qwen/all/grse/{i}", "grse", "hotpotqa", "qwen", "grse", H + d)
for i, d in enumerate(["grpo_hotpotqa_structured_gemma31_20261017_234458_5fbdfe69", "grpo_hotpotqa_structured_gemma31_s43_20261018_042733_c2cce473", "grpo_hotpotqa_structured_gemma31_s44_20261018_021731_b11d9b66"]):
    add(f"hp/gemma/all/grse/{i}", "grse", "hotpotqa", "gemma", "grse", H + d)
for i, sd in enumerate(["s42", "s43", "s44"]):
    add(f"mq/qwen/all/grse/{i}", "grse", "musique", "qwen", "grse", find(f"grpo_rebuttal_mq_grse_{sd}"))
    add(f"mq/gemma/all/grse/{i}", "grse", "musique", "gemma", "grse", find(f"grpo_rebuttal_g31mq_grse_{sd}"))
M = R + "runs/"
for i, d in enumerate(["skillevo_decentralized_qwen38_musique_fmt_r1_20261208_170059", "skillevo_decentralized_qwen38_musique_fmt_r2_20261209_123905", "skillevo_decentralized_qwen38_musique_fmt_r3_20261209_173321"]):
    add(f"mq/qwen/all/mask/{i}", "mask", "musique", "qwen", "mask", M + d)
for i, d in enumerate(["skillevo_decentralized_gemma31_musique_fmt_r1_20261210_072526", "skillevo_decentralized_gemma31_musique_fmt_r2_20261210_075757", "skillevo_decentralized_gemma31_musique_fmt_r3_20261210_091921"]):
    add(f"mq/gemma/all/mask/{i}", "mask", "musique", "gemma", "mask", M + d)
Q = "/media/Datacenter_storage/yanan/grse_pw_qwen_002a_20261217/experiments/"
for i, d in enumerate(["grpo_phantomwiki_q002_grse_s42_20261217_114320_6abd426d", "grpo_phantomwiki_q002_grse_s43_20261218_023152_135768d0", "grpo_phantomwiki_q002_grse_s44_20261218_024857_8c7fb436"]):
    add(f"pw/qwen/all/grse/{i}", "grse", "phantomwiki", "qwen", "grse", Q + "grpo/runs/" + d)
for i, d in enumerate(["maskills_phantomwiki_q002_r1_20261218_171831", "maskills_phantomwiki_q002_r2_20261218_190451", "maskills_phantomwiki_q002_r3_20261219_055650"]):
    add(f"pw/qwen/all/mask/{i}", "mask", "phantomwiki", "qwen", "mask", Q + "runs/" + d)
F = "/media/Datacenter_storage/yanan/grse_pw_gemma_fix_20261220/experiments/"
add("pw/gemma/all/grse/0", "grse", "phantomwiki", "gemma", "grse", G + "grpo_phantomwiki_g31fix_grse_s42_20261220_142704_83b480dd")
add("pw/gemma/all/grse/1", "grse", "phantomwiki", "gemma", "grse", G + "grpo_phantomwiki_g31fix_grse_s43_20261220_142714_340d7584")
add("pw/gemma/all/grse/2", "grse", "phantomwiki", "gemma", "grse", F + "grpo/runs/grpo_phantomwiki_g31fix_grse_s44_20261220_133707_7186e663")
add("pw/gemma/all/mask/0", "mask", "phantomwiki", "gemma", "mask", M + "maskills_phantomwiki_g31fix_r1_20261220_142825")
add("pw/gemma/all/mask/1", "mask", "phantomwiki", "gemma", "mask", F + "runs/maskills_phantomwiki_g31fix_r2_20261220_133647")
add("pw/gemma/all/mask/2", "mask", "phantomwiki", "gemma", "mask", F + "runs/maskills_phantomwiki_g31fix_r3_20261221_052224")

labs = [r["label"] for r in rows]
dup = [l for l, n in collections.Counter(labs).items() if n > 1]
assert not dup, dup
keys = ["label", "setting", "task", "actor", "family", "run_dir", "role"]
here = os.path.dirname(os.path.abspath(__file__))
for host, pre in [("003a", "/media/"), ("rohpc", "/rodata/")]:
    with open(os.path.join(here, f"runs_{host}.tsv"), "w") as f:
        w = csv.DictWriter(f, keys, delimiter="\t")
        w.writeheader()
        for r in rows:
            if r["run_dir"].startswith(pre):
                w.writerow(r)
print(len(rows), collections.Counter((r["run_dir"][:7], r["label"].split("/")[0]) for r in rows))
