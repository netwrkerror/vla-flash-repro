/opt/venv-server/bin/python -c 'from huggingface_hub import hf_hub_download
for s in ['"'"'libero_spatial'"'"', '"'"'libero_object'"'"', '"'"'libero_goal'"'"', '"'"'libero_10'"'"']:
    print(hf_hub_download('"'"'Dexmal/RealtimeVLA-Flash'"'"', f'"'"'draft_{s}.pt'"'"', revision='"'"'77b9a6f88fb100230bc78cb4cb361bd2e586f9fb'"'"', local_dir='"'"'/ckpts/drafts'"'"'))'