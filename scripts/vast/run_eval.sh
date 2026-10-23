#!/bin/bash
# Runs on the rented vast.ai GPU as the container command; all output goes to the container log,
# which we read back through the vast.ai API. Inputs (env): WHEELS_URL, DATA_URL, MODEL_URL are
# short-lived signed download links (no account tokens leave our session); CELL_B64 is the eval cell.
set -x
mkdir -p /kaggle/input/gemma-4-developer-agent /kaggle/input/gemma-4-developer-agent-wheelhouse \
         /kaggle/input/gemma-4/other/gemma-4-31b-it-qat-w4a16-ct/1 /kaggle/working
apt-get update -qq && apt-get install -y -qq python3-pip python3-venv git curl >/dev/null
python3 -m venv /opt/venv && . /opt/venv/bin/activate
dl() { for i in 1 2 3 4; do curl -sSfL "$1" -o "$2" && return 0; sleep 10; done; return 1; }
dl "$WHEELS_URL" /root/wheels.zip && dl "$DATA_URL" /root/data.zip && dl "$MODEL_URL" /root/model.tar.gz || { echo DOWNLOAD_FAILED; sleep infinity; }
python3 -m zipfile -e /root/wheels.zip /kaggle/input/gemma-4-developer-agent-wheelhouse && rm /root/wheels.zip
python3 -m zipfile -e /root/data.zip /kaggle/input/gemma-4-developer-agent && rm /root/data.zip
tar xzf /root/model.tar.gz -C /kaggle/input/gemma-4/other/gemma-4-31b-it-qat-w4a16-ct/1 && rm /root/model.tar.gz
set +x
pip install -q vllm==0.19.1 && pip install -q $(ls /kaggle/input/gemma-4-developer-agent-wheelhouse/*.whl | grep -v -e '/vllm-' -e cutlass) pandas pyyaml || echo PIP_WARN
echo "$CELL_B64" | base64 -d | gunzip > /root/cell.py
cd /kaggle/working && python3 -u /root/cell.py 2>&1 | grep -E 'RESULT|Tasks:|vLLM server|Error|Traceback|SUMMARY|resolved|ALL DONE|total |MISSING'
echo "=== CSV BEGIN"; cat /kaggle/working/our_eval.csv; echo "=== CSV END"
echo "EVAL_FINISHED"; sleep infinity
