"""Reproducible train/validation/test pipeline: character n-gram SVM and KNN.
Training and inference both operate on the same scheme-stripped URL form.
Run from project root: python -m models.train_improved
"""
import json, pickle, time
from pathlib import Path
import numpy as np
import joblib
from sklearn.model_selection import GroupShuffleSplit
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC
from sklearn.neighbors import KNeighborsClassifier
from sklearn.decomposition import TruncatedSVD
from sklearn.preprocessing import Normalizer
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix, roc_auc_score
from sklearn.linear_model import LogisticRegression
from models.url_features import CHAR_VOCAB

ROOT = Path(__file__).resolve().parent.parent
INV = {v:k for k,v in CHAR_VOCAB.items() if isinstance(k,str) and len(k)==1}

def decode(x):
    return [''.join(INV.get(int(c),'') for c in row if c != 0) for row in x]

def canonical(s):
    # The supplied Kaggle corpus stores scheme-less URL strings. Keep the
    # hostname/path/question portion for both model fitting and inference.
    s=s.strip().lower()
    if s.startswith('https://'): s=s[8:]
    elif s.startswith('http://'): s=s[7:]
    return s

def evaluate(y,prob,threshold):
    pred=(prob>=threshold).astype(int)
    tn,fp,fn,tp=confusion_matrix(y,pred,labels=[0,1]).ravel()
    return dict(accuracy=float(accuracy_score(y,pred)),precision=float(precision_score(y,pred,zero_division=0)),recall=float(recall_score(y,pred,zero_division=0)), f1=float(f1_score(y,pred,zero_division=0)),fpr=float(fp/(tn+fp)),fnr=float(fn/(tp+fn)),roc_auc=float(roc_auc_score(y,prob)),confusion_matrix=[[int(tn),int(fp)],[int(fn),int(tp)]],sample_count=int(len(y)))

def main():
    t=time.time()
    train=pickle.load(open(ROOT/'data/kaggle_train.pkl','rb'))
    test=pickle.load(open(ROOT/'data/kaggle_test.pkl','rb'))
    urls=[canonical(s) for s in decode(train['X'])]
    y=np.asarray(train['y'],int)
    test_urls=[canonical(s) for s in decode(test['X'])]
    yt=np.asarray(test['y'],int)
    print('Decoded:',len(urls),len(test_urls), flush=True)
    # Remove duplicate URLs from the training set; conflicting labels are excluded.
    labels={}
    for u,label in zip(urls,y): labels.setdefault(u,set()).add(int(label))
    unique=[(u,next(iter(labs))) for u,labs in labels.items() if len(labs)==1]
    removed=len(urls)-len(unique)
    urls=[r[0] for r in unique]; y=np.array([r[1] for r in unique])
    print('Removed duplicate/conflicting training URLs:',removed,flush=True)
    # Validation hosts are absent from fitting, reducing same-domain leakage.
    def host(s): return s.split('/')[0].split('?')[0].split(':')[0]
    groups=[host(u) for u in urls]
    fit_idx,val_idx=next(GroupShuffleSplit(n_splits=1,test_size=.20,random_state=42).split(urls,y,groups))
    fit_urls=[urls[i] for i in fit_idx]; val_urls=[urls[i] for i in val_idx]
    yf=y[fit_idx]; yv=y[val_idx]
    v=TfidfVectorizer(analyzer='char',ngram_range=(2,5),min_df=3,max_features=60000,sublinear_tf=True,dtype=np.float32)
    X=v.fit_transform(fit_urls); V=v.transform(val_urls)
    print('TF-IDF',X.shape,'seconds',round(time.time()-t),flush=True)
    svm=LinearSVC(C=1.0,dual=False,max_iter=2500,random_state=42)
    svm.fit(X,yf)
    print('SVM fitted',round(time.time()-t),flush=True)
    # Fit calibration on held-out training validation (not on the test partition).
    dec=svm.decision_function(V).reshape(-1,1)
    cal=LogisticRegression(random_state=42).fit(dec,yv)
    ps=cal.predict_proba(dec)[:,1]
    # KNN in compact LSA space rather than expensive full-dimensional brute force.
    svd=TruncatedSVD(n_components=64,n_iter=4,random_state=42)
    N=Normalizer()
    Z=N.fit_transform(svd.fit_transform(X))
    zv=N.transform(svd.transform(V))
    # Full set fits in compact space; leave enough room for memory limits.
    knn=KNeighborsClassifier(n_neighbors=15,weights='distance',metric='euclidean',algorithm='brute',n_jobs=2)
    from sklearn.model_selection import train_test_split
    kid,_=train_test_split(np.arange(len(yf)),train_size=14000,stratify=yf,random_state=42)
    knn.fit(Z[kid],yf[kid])
    pk=knn.predict_proba(zv)[:,1]
    print('KNN validation predictions',round(time.time()-t),flush=True)
    # Model weight and threshold chosen ONLY with validation data.
    candidates=[]
    for w in [0.5,0.65,0.8]:
      pv=w*ps+(1-w)*pk
      for th in np.arange(.3,.851,.025):
       m=evaluate(yv,pv,th)
       # Operational target: <=5% false positives, favor recall when meeting it.
       if m['fpr']<=.05: candidates.append((m['f1'],m['recall'],w,float(th),m))
    if candidates:
      best=max(candidates,key=lambda x:(x[0],x[1])); _,_,w,threshold,vm=best
    else:
      # If FPR target cannot be met in validation, minimize FPR while retaining recall.
      opts=[(evaluate(yv,w*ps+(1-w)*pk,th),w,float(th)) for w in [0.5,0.65,0.8] for th in np.arange(.4,.9,.025)]
      vm,w,threshold=min(opts,key=lambda x:(abs(x[0]['fpr']-.05),-x[0]['f1']))
    print('Validation chosen: weight',w,'threshold',threshold,vm,flush=True)
    T=v.transform(test_urls)
    pst=cal.predict_proba(svm.decision_function(T).reshape(-1,1))[:,1]
    pkt=np.concatenate([knn.predict_proba(N.transform(svd.transform(T[i:i+256])))[:,1] for i in range(0,T.shape[0],256)])
    train_hosts={host(u) for u in fit_urls}
    fit_url_set=set(fit_urls)
    clean_mask=np.array([u not in fit_url_set for u in test_urls],dtype=bool)
    clean_domain_mask=np.array([host(u) not in train_hosts for u in test_urls],dtype=bool)
    full_prob=w*pst+(1-w)*pkt
    results={'svm':evaluate(yt,pst,.5),'knn':evaluate(yt,pkt,.5),'ensemble':evaluate(yt,full_prob,threshold),
      'unseen_exact_urls':evaluate(yt[clean_mask],full_prob[clean_mask],threshold),
      'unseen_training_hosts':evaluate(yt[clean_domain_mask],full_prob[clean_domain_mask],threshold),
      'validation':vm,'training':{'source':'data/kaggle_train.pkl','test_source':'data/kaggle_test.pkl','fit_count':len(fit_idx),'validation_count':len(val_idx),'test_count':len(yt),'svm_weight':float(w),'decision_threshold':float(threshold),'feature_type':'character n-gram TF-IDF (2-5) for SVM; 64D SVD for KNN','model_selection':'train validation only, test kept held out','note':'Test split originates from supplied project data and overlaps in exact URLs and domains; unseen-URL/host subsets are reported separately. URL-only classification is not verified website safety.'}}
    joblib.dump({'vectorizer':v,'svm':svm,'calibrator':cal,'svd':svd,'normalizer':N,'knn':knn,'svm_weight':float(w),'threshold':float(threshold)},ROOT/'models/classifiers.joblib',compress=3)
    (ROOT/'models/metrics.json').write_text(json.dumps(results,indent=2),encoding='utf8')
    print('TEST',results['ensemble'],'elapsed',round(time.time()-t),flush=True)

if __name__=='__main__':main()
