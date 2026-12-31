# Context Weigh 1.0.0 · Ten repository benchmark

For each project I chose a task and an expected file before running the comparison. At an 8,000-token budget the original [release candidate](https://github.com/ontaraai1207/context-weigh/commit/ad2667d6a84e77dfe92e81553d3e5531550a4b29) included 8 of the 10 files, including two outlines. The revised selector included all 10 in full, nine in first position. These are development examples used to tune ranking. They do not establish accuracy on unseen tasks.

## Token counts

All counts below use cl100k_base, including the recount of default-mode output. Raw is the sum over the tracked text files, without Markdown separators. Repomix 1.20.0 packs the project using its default filters and Markdown output. Context Weigh builds a task-specific bundle. The two tools have different scopes. Smaller output alone does not establish better answers or lower bills.

| Project and tag | Raw | Repomix | Default recounted | Exact mode | Exact rank | Exact ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [pallets/flask 3.1.2](https://github.com/pallets/flask/tree/3.1.2) | 390,172 | 281,865 | 7,242 | 7,972 | 1 | 856.4 |
| [psf/requests v2.32.5](https://github.com/psf/requests/tree/v2.32.5) | 718,230 | 676,739 | 6,733 | 7,993 | 1 | 560.7 |
| [pallets/click 8.2.1](https://github.com/pallets/click/tree/8.2.1) | 280,325 | 212,675 | 7,180 | 7,997 | 1 | 620.5 |
| [encode/httpx 0.28.1](https://github.com/encode/httpx/tree/0.28.1) | 253,106 | 188,662 | 7,455 | 7,967 | 1 | 822.5 |
| [pallets/jinja 3.1.6](https://github.com/pallets/jinja/tree/3.1.6) | 240,571 | 243,348 | 6,841 | 8,000 | 1 | 1,357.3 |
| [Textualize/rich v13.9.4](https://github.com/Textualize/rich/tree/v13.9.4) | 2,131,219 | 2,124,728 | 6,833 | 7,981 | 1 | 3,974.1 |
| [expressjs/express v5.1.0](https://github.com/expressjs/express/tree/v5.1.0) | 196,032 | 201,331 | 8,276 | 7,998 | 1 | 755.6 |
| [axios/axios v1.11.0](https://github.com/axios/axios/tree/v1.11.0) | 1,550,021 | 202,048 | 7,541 | 7,987 | 1 | 2,062.3 |
| [go-chi/chi v5.2.1](https://github.com/go-chi/chi/tree/v5.2.1) | 96,843 | 97,186 | 7,765 | 7,995 | 1 | 656.0 |
| [BurntSushi/toml v1.4.0](https://github.com/BurntSushi/toml/tree/v1.4.0) | 118,358 | 144,890 | 9,121 | 7,994 | 2 | 3,114.8 |

The median reduction versus the raw file sum was 97.0% with exact mode. The fixed budget drives this number. It measures how much text was left out. It cannot tell us whether a developer has all the context needed to finish a change.

The default four-bytes-per-token estimate exceeded the actual 8,000-token cap on Express and TOML. Exact mode stayed under or at the cap in all ten runs. Its counts cover Markdown only, before chat wrappers, instructions and model output.

## What changed

- Requests and Express were losing useful files because assignments from a function or property looked like literal secrets. The detector now recognizes common code references and Python conditionals. Literal and sensitive-path checks remain in place. Review every bundle before sharing.
- Plural filenames can match a singular task term. Supporting tests get less weight unless the task asks about tests. TOML's target file ranked second.
- Supplying the official cl100k_base vocabulary now counts the assembled Markdown locally. The extra work is visible in the timing results.

## Reproduction

Run from a full clone on Linux using Python 3.12, Git and Node 24. The benchmark downloads public tag archives, a tokenizer vocabulary and dependencies. It needs no paid service. Repository contents are read as data. Use only the pinned, reviewed task manifest and a trusted baseline.

```sh
python -m pip install tiktoken==0.14.0 requests
npm install --prefix /tmp/cw-tools --ignore-scripts repomix@1.20.0
curl -fsSL https://openaipublic.blob.core.windows.net/encodings/cl100k_base.tiktoken -o /tmp/cl100k_base.tiktoken
python benchmarks/run.py --repomix /tmp/cw-tools/node_modules/.bin/repomix --vocabulary /tmp/cl100k_base.tiktoken --output /tmp/results.json
```

The harness verifies archive digests, stages regular files in isolated Git trees, and disables recency weighting so extraction order cannot favor a file. It uses one reference run and three runs per revised mode. Reported time is median bundle construction time in milliseconds and excludes downloads, model initialization and validation. The secondary count uses tiktoken's reference encoding. Timings vary by machine. No model was asked to solve the tasks.

[Tasks and target files](tasks.json) · [Raw results](results.json) · [Archive digests](hashes.json) · [Runner](run.py)
