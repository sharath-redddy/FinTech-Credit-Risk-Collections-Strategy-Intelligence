"""Six-month origination PD demonstration; no outcome-derived predictors."""
import json
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.calibration import CalibratedClassifierCV, calibration_curve
from sklearn.impute import SimpleImputer
from sklearn.metrics import (accuracy_score, average_precision_score, balanced_accuracy_score, brier_score_loss, confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score, roc_curve, precision_recall_curve)
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.inspection import permutation_importance
from src.config import PROJECT_ROOT, END_DATE

MARTS_DIR = PROJECT_ROOT / 'data/marts'
REPORTS_DIR = PROJECT_ROOT / 'outputs/reports'
MODELS_DIR = PROJECT_ROOT / 'models'
CUTOFF = pd.Timestamp(END_DATE)
TIME_SPLIT = pd.Timestamp('2025-07-01')
from src.analytics.risk_definitions import LGD
THRESHOLD = .10
NUMERIC_FEATURES = ['monthly_income','credit_score','debt_to_income_ratio','underwriting_score','principal_amount','interest_rate','tenure_months','emi_amount','loan_to_income_ratio']
CATEGORICAL_FEATURES = ['employment_type','loan_product','purpose_category','risk_band']
FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES

def make_target(df):
    df = df.copy()
    df['disbursement_date'] = pd.to_datetime(df['disbursement_date'], errors='raise')
    df['default_date'] = pd.to_datetime(df['default_date'], errors='raise')
    if df.disbursement_date.isna().any() or (df.disbursement_date > CUTOFF).any():
        raise ValueError('Invalid disbursement dates')
    if ((df.default_date < df.disbursement_date) | (df.default_date > CUTOFF)).any():
        raise ValueError('Invalid default dates')
    df['horizon_end'] = df.disbursement_date + pd.DateOffset(months=6)
    df['matured'] = df.horizon_end <= CUTOFF
    known_default = df.default_date.notna() & (df.default_date <= df.horizon_end)
    df['target_observed'] = df.matured | known_default
    df['target_6m'] = known_default.astype('Int64').where(df.target_observed)
    return df

def load_data():
    p = PROJECT_ROOT / 'data/processed'
    l = pd.read_csv(p/'loans_clean.csv')
    a = pd.read_csv(p/'loan_applications_clean.csv')
    c = pd.read_csv(p/'customers_clean.csv')
    df = l.merge(a[['application_id','customer_id','loan_product','purpose_category','risk_band','underwriting_score']], on=['application_id','customer_id'], validate='one_to_one', how='left', indicator=True)
    if not df['_merge'].eq('both').all(): raise ValueError('Missing application')
    df = df.drop(columns='_merge').merge(c[['customer_id','state','employment_type','monthly_income','credit_score','debt_to_income_ratio']], on='customer_id', how='left', validate='many_to_one', indicator=True)
    if not df['_merge'].eq('both').all(): raise ValueError('Missing customer')
    df = df.drop(columns='_merge')
    df['loan_to_income_ratio'] = df.principal_amount / df.monthly_income.clip(lower=1)
    return make_target(df)

def grouped_splits(df, n=5):
    y = df.target_6m.astype(int)
    splits = list(StratifiedGroupKFold(n_splits=n, shuffle=True, random_state=42).split(df, y, df.customer_id))
    for tr, te in splits:
        if set(df.iloc[tr].customer_id) & set(df.iloc[te].customer_id): raise ValueError('Customer overlap')
        if y.iloc[tr].nunique()!=2 or y.iloc[te].nunique()!=2: raise ValueError('Both classes required')
    return splits

def temporal_split(df):
    tr = np.flatnonzero(df.horizon_end < TIME_SPLIT)
    te = np.flatnonzero(df.disbursement_date >= TIME_SPLIT)
    if not len(tr) or not len(te): raise ValueError('Empty temporal split')
    return tr, te

def estimator(name):
    pre = ColumnTransformer([('num', Pipeline([('fill',SimpleImputer(strategy='median')),('scale',StandardScaler())]), NUMERIC_FEATURES), ('cat',Pipeline([('fill',SimpleImputer(strategy='most_frequent')),('encode',OneHotEncoder(handle_unknown='ignore'))]), CATEGORICAL_FEATURES)])
    model = {'Baseline': DummyClassifier(strategy='prior'), 'Logistic Regression': LogisticRegression(max_iter=1000, random_state=42), 'Random Forest': RandomForestClassifier(n_estimators=150,max_depth=10,min_samples_leaf=20,random_state=42,n_jobs=2)}[name]
    return Pipeline([('preprocessor',pre),('model',model)])

def fit_model(name, df):
    model = estimator(name)
    if name != 'Baseline':
        model = CalibratedClassifierCV(model, method='sigmoid', cv=grouped_splits(df,3))
    return model.fit(df[FEATURES],df.target_6m.astype(int))

def evaluate(y,p):
    pred = p >= THRESHOLD
    tn,fp,fn,tp = confusion_matrix(y,pred,labels=[0,1]).ravel()
    return dict(roc_auc=roc_auc_score(y,p),average_precision=average_precision_score(y,p),accuracy=accuracy_score(y,pred),precision=precision_score(y,pred,zero_division=0),recall=recall_score(y,pred,zero_division=0),f1_score=f1_score(y,pred,zero_division=0),specificity=tn/(tn+fp),balanced_accuracy=balanced_accuracy_score(y,pred),brier_score=brier_score_loss(y,p),true_negative=tn,false_positive=fp,false_negative=fn,true_positive=tp)

def assign_model_risk_band(p):
    return np.select([p>=.20,p>=.10,p>=.05],['Critical','High','Medium'],default='Low')

def train_model():
    df = load_data(); m = df.loc[df.matured].reset_index(drop=True)
    # Keep complete cohorts for fixed-horizon classification to avoid selecting recent positives.
    early_defaults = int((~df.matured & df.target_6m.eq(1).fillna(False)).sum())
    censored = int(df.target_6m.isna().sum())
    splits = grouped_splits(m); tr,te = temporal_split(m)
    y = m.target_6m.astype(int).to_numpy(); names=['Baseline','Logistic Regression','Random Forest']
    rows=[]; evals=[]; curves=[]; thresholds=[]; oof={}; temporal_models={}
    for name in names:
        p=np.full(len(m),np.nan)
        for fold,(a,b) in enumerate(splits):
            fit=fit_model(name,m.iloc[a]); p[b]=fit.predict_proba(m.iloc[b][FEATURES])[:,1]
        if not np.isfinite(p).all(): raise ValueError('Incomplete cross-fit')
        oof[name]=p
        fit=fit_model(name,m.iloc[tr]); temporal_models[name]=fit
        q=fit.predict_proba(m.iloc[te][FEATURES])[:,1]
        for scheme,idx,prob in [('grouped_oof',np.arange(len(m)),p),('out_of_time',te,q)]:
            yy=y[idx]; rows.append(dict(model=name,validation=scheme,test_rows=len(idx),default_rate=yy.mean(),**evaluate(yy,prob)))
            e=m.iloc[idx][['loan_id','customer_id','disbursement_date','horizon_end','target_6m']].copy(); e['model']=name;e['validation']=scheme;e['probability']=prob;evals.append(e)
            fpr,tpr,_=roc_curve(yy,prob); pr,re,_=precision_recall_curve(yy,prob); obs,avg=calibration_curve(yy,prob,n_bins=10,strategy='quantile')
            for kind,x,z in [('ROC',fpr,tpr),('PR',re,pr),('Calibration',avg,obs)]:
                curves.extend(dict(model=name,validation=scheme,curve=kind,x=i,y=j) for i,j in zip(x,z))
            for t in [.025,.05,.075,.10,.15,.20,.30,.50]:
                tn,fp,fn,tp=confusion_matrix(yy,prob>=t,labels=[0,1]).ravel();thresholds.append(dict(model=name,validation=scheme,threshold=t,tn=tn,fp=fp,fn=fn,tp=tp,illustrative_cost=fp+5*fn))
    # RF is preselected for compatibility; evaluation is not used to tune it.
    name='Random Forest'; production=fit_model(name,m)
    prob=production.predict_proba(df[FEATURES])[:,1]
    source=np.full(len(df),'retrospective_full_mature_cohort_model',dtype=object)
    prob[df.matured.to_numpy()]=oof[name];source[df.matured.to_numpy()]='retrospective_customer_grouped_oof'
    pred=df[['loan_id','customer_id','state','employment_type','loan_product','risk_band','principal_amount','current_outstanding','default_flag','write_off_flag','disbursement_date','horizon_end','target_6m']].copy()
    pred['prediction_source']=source;pred['predicted_default_probability']=prob
    pred['model_risk_band']=assign_model_risk_band(prob);pred['loss_given_default']=LGD
    pred['exposure_at_default']=pred.current_outstanding.clip(lower=0).where(pred.write_off_flag.eq(0),0)
    pred['model_expected_credit_loss']=(prob*LGD*pred.exposure_at_default).round(2)
    pred['ecl_definition']='origination_pd_times_current_eligible_exposure_not_current_pd'
    for d in [MARTS_DIR,REPORTS_DIR,MODELS_DIR]:d.mkdir(parents=True,exist_ok=True)
    comparison=pd.DataFrame(rows);comparison.to_csv(REPORTS_DIR/'default_risk_model_comparison.csv',index=False)
    pd.concat(evals).to_csv(REPORTS_DIR/'default_risk_evaluation_predictions.csv',index=False)
    pd.DataFrame(curves).to_csv(REPORTS_DIR/'default_risk_curves.csv',index=False)
    pd.DataFrame(thresholds).to_csv(REPORTS_DIR/'default_risk_threshold_analysis.csv',index=False)
    primary=comparison.query("model == 'Random Forest' and validation == 'out_of_time'").iloc[0].to_dict()
    metrics={ 'rows_total':len(df),'matured_rows':len(m),'censored_rows':censored,'known_early_default_rows':early_defaults,'known_target_rows':int(df.target_observed.sum()),'train_rows':len(tr),'test_rows':len(te),**{k:v for k,v in primary.items() if k not in ['model','validation','test_rows']}}
    pd.DataFrame(metrics.items(),columns=['metric','value']).to_csv(REPORTS_DIR/'default_risk_model_metrics.csv',index=False)
    importance=permutation_importance(temporal_models[name],m.iloc[te][FEATURES],y[te],scoring='roc_auc',n_repeats=3,random_state=42,n_jobs=1)
    pd.DataFrame({'feature':FEATURES,'importance':importance.importances_mean,'std':importance.importances_std}).sort_values('importance',ascending=False).to_csv(REPORTS_DIR/'default_risk_feature_importance.csv',index=False)
    pred.to_csv(MARTS_DIR/'mart_default_risk_predictions.csv',index=False)
    joblib.dump(production,MODELS_DIR/'default_risk_model.pkl')
    manifest=dict(cutoff=str(CUTOFF.date()),temporal_split=str(TIME_SPLIT.date()),horizon_months=6,features=FEATURES,lgd=LGD,threshold=THRESHOLD,grouped_folds=5,temporal_train_rows=len(tr),temporal_test_rows=len(te),temporal_customer_overlap=len(set(m.iloc[tr].customer_id)&set(m.iloc[te].customer_id)),matured_rows=len(m),censored_rows=censored,known_early_default_rows=early_defaults,known_target_rows=int(df.target_observed.sum()),prediction_interpretation='retrospective_not_origination_time')
    (REPORTS_DIR/'default_risk_validation_manifest.json').write_text(json.dumps(manifest,indent=2))
    print(comparison.to_string(index=False));print(json.dumps(manifest,indent=2))

if __name__=='__main__': train_model()
