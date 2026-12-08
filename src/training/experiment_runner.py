"""Chronological, mini-batch PyTorch experiment runner."""
from __future__ import annotations
import copy
from pathlib import Path
from typing import Dict, Optional
import numpy as np
import torch
from torch.utils.data import DataLoader, TensorDataset
from src.models.baseline import SingleTaskLSTM
from src.models.multitask import MultiTaskLSTM
from src.models.full_relational_model import RelationalMultiTaskModel
from src.training.evaluation import compute_classification_metrics, compute_regression_metrics

class ExperimentRunner:
 def __init__(self,device:Optional[str]=None,checkpoint_dir:Optional[str]=None):
  self.device=torch.device(device or ('cuda' if torch.cuda.is_available() else 'cpu')); self.checkpoint_dir=Path(checkpoint_dir) if checkpoint_dir else None
  if self.checkpoint_dir:self.checkpoint_dir.mkdir(parents=True,exist_ok=True)
 def chronological_split(self,dataset,train_ratio=.7,val_ratio=.15,test_ratio=.15):
  if not np.isclose(train_ratio+val_ratio+test_ratio,1):raise ValueError('Ratios must sum to 1.0')
  n=len(dataset['X']); a,b=int(n*train_ratio),int(n*(train_ratio+val_ratio))
  if not a or a==b or b==n:raise ValueError('Split ratios leave an empty chronological partition.')
  return {k:{name:v[s] for name,v in dataset.items()} for k,s in {'train':slice(None,a),'val':slice(a,b),'test':slice(b,None)}.items()}
 def _t(self,x):return torch.as_tensor(x,dtype=torch.float32,device=self.device)
 @staticmethod
 def _scale(x):
  m,s=float(np.mean(x)),float(np.std(x));return m,s if s>=1e-8 else 1.
 def _fit(self,model,train_x,val_x,train_y,val_y,predict,loss,epochs,batch_size,lr,patience,lr_patience,lr_factor,min_lr):
  loader=DataLoader(TensorDataset(*[self._t(x) for x in train_x],self._t(train_y)),batch_size=min(batch_size,len(train_y)),shuffle=True)
  vx=tuple(self._t(x) for x in val_x);vy=self._t(val_y);opt=torch.optim.Adam(model.parameters(),lr=lr);sch=torch.optim.lr_scheduler.ReduceLROnPlateau(opt,'min',factor=lr_factor,patience=lr_patience,min_lr=min_lr);best=float('inf');state=None;stale=0;history=[]
  for epoch in range(1,epochs+1):
   model.train();total=count=0
   for *x,y in loader:
    opt.zero_grad(set_to_none=True);l=loss(predict(model,*x),y);l.backward();opt.step();total+=l.item()*len(y);count+=len(y)
   model.eval()
   with torch.no_grad():vl=float(loss(predict(model,*vx),vy))
   sch.step(vl);history.append({'epoch':epoch,'train_loss':total/count,'val_loss':vl,'learning_rate':opt.param_groups[0]['lr']})
   if vl<best-1e-12:best,be,state,stale=vl,epoch,copy.deepcopy(model.state_dict()),0
   else:
    stale+=1
    if stale>=patience:break
  model.load_state_dict(state);return history,be,best
 def _save(self,m,name,input_dim,hidden_dim,cfg,epoch,loss):
  if not self.checkpoint_dir:return None
  p=self.checkpoint_dir/(name+'.pt');torch.save({'model_state_dict':m.state_dict(),'model':name,'input_dim':input_dim,'hidden_dim':hidden_dim,'training_config':cfg,'best_epoch':epoch,'best_val_loss':loss},p);return str(p)
 def _plot(self,h,name):
  if not self.checkpoint_dir:return None
  try:
   import matplotlib.pyplot as plt
   p=self.checkpoint_dir/(name+'_loss.png');plt.plot([x['epoch'] for x in h],[x['train_loss'] for x in h],label='train');plt.plot([x['epoch'] for x in h],[x['val_loss'] for x in h],label='validation');plt.legend();plt.xlabel('Epoch');plt.ylabel('Loss');plt.tight_layout();plt.savefig(p);plt.close();return str(p)
  except ImportError:return None
 def run_single_task_price_experiment(self,dataset,input_dim,hidden_dim=32,epochs=5,lr=1e-3,target_key='y_price',*,batch_size=64,patience=5,lr_patience=2,lr_factor=.5,min_lr=1e-6):
  s=self.chronological_split(dataset);m,sd=self._scale(s['train'][target_key]);model=SingleTaskLSTM(input_dim,hidden_dim,task='price').to(self.device);h,e,b=self._fit(model,[s['train']['X']],[s['val']['X']],(s['train'][target_key]-m)/sd,(s['val'][target_key]-m)/sd,lambda q,x:q(x),lambda p,y:torch.nn.functional.mse_loss(p,y),epochs,batch_size,lr,patience,lr_patience,lr_factor,min_lr)
  with torch.no_grad():v=model(self._t(s['val']['X'])).cpu().numpy()*sd+m;t=model(self._t(s['test']['X'])).cpu().numpy()*sd+m
  name='single_task_price' if target_key=='y_price' else 'single_task_return';cfg={'epochs_requested':epochs,'batch_size':batch_size,'hidden_dim':hidden_dim,'lr':lr,'patience':patience};return {'model':name,'metrics':compute_regression_metrics(s['val'][target_key],v),'test_metrics':compute_regression_metrics(s['test'][target_key],t),'loss':h[-1]['train_loss'],'history':h,'best_epoch':e,'best_val_loss':b,'training_config':cfg,'checkpoint':self._save(model,name,input_dim,hidden_dim,cfg,e,b),'loss_plot':self._plot(h,name)}
 def run_multitask_experiment(self,dataset,input_dim,hidden_dim=32,epochs=5,lr=1e-3,target_key='y_price',**kw):
  s=self.chronological_split(dataset);m,sd=self._scale(s['train'][target_key]);vm,vs=self._scale(s['train']['y_volatility']);pack=lambda p:np.column_stack(((s[p][target_key]-m)/sd,s[p]['y_direction'],(s[p]['y_volatility']-vm)/vs)).astype('float32');loss=lambda p,y:torch.nn.functional.mse_loss(p['price'],y[:,0])+torch.nn.functional.binary_cross_entropy(p['direction'],y[:,1])+torch.nn.functional.mse_loss(p['volatility'],y[:,2]);model=MultiTaskLSTM(input_dim,hidden_dim).to(self.device);h,e,b=self._fit(model,[s['train']['X']],[s['val']['X']],pack('train'),pack('val'),lambda q,x:q(x),loss,epochs,kw.get('batch_size',64),lr,kw.get('patience',5),kw.get('lr_patience',2),kw.get('lr_factor',.5),kw.get('min_lr',1e-6))
  def met(p,o):return {('price' if target_key=='y_price' else 'return'):compute_regression_metrics(s[p][target_key],o['price'].cpu().numpy()*sd+m),'direction':compute_classification_metrics(s[p]['y_direction'].astype(int),(o['direction'].cpu().numpy()>=.5).astype(int)),'volatility':compute_regression_metrics(s[p]['y_volatility'],o['volatility'].cpu().numpy()*vs+vm)}
  with torch.no_grad():v,t=model(self._t(s['val']['X'])),model(self._t(s['test']['X']))
  cfg={'epochs_requested':epochs,'batch_size':kw.get('batch_size',64),'hidden_dim':hidden_dim,'lr':lr,'patience':kw.get('patience',5)};return {'model':'multitask' if target_key=='y_price' else 'multitask_return','metrics':met('val',v),'test_metrics':met('test',t),'loss':h[-1]['train_loss'],'history':h,'best_epoch':e,'best_val_loss':b,'training_config':cfg,'checkpoint':self._save(model,'multitask',input_dim,hidden_dim,cfg,e,b),'loss_plot':self._plot(h,'multitask')}
 def run_relational_experiment(self,*args,**kwargs):
  raise NotImplementedError('Relational runner requires the same mini-batch upgrade before use.')
