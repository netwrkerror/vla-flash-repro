/opt/venv-server/bin/python -c 'import json, safetensors.torch as st
from openpi.training import config as c
from openpi.models_pytorch.pi0_pytorch import PI0Pytorch
m = PI0Pytorch(c.get_config('"'"'pi0_libero'"'"').model)
sd = st.load_file('"'"'/ckpts/pi0_libero_pytorch/model.safetensors'"'"')
mk, fk = set(m.state_dict()), set(sd)
print(json.dumps({'"'"'model_keys'"'"': len(mk), '"'"'file_keys'"'"': len(fk), '"'"'missing'"'"': sorted(mk - fk), '"'"'unexpected'"'"': sorted(fk - mk), '"'"'file_dtypes'"'"': sorted({str(v.dtype) for v in sd.values()})}))'