"""Small, offline supervised TF-IDF nearest-neighbour NLP classifier."""
import json, math, re
from collections import Counter
from pathlib import Path
MODEL = json.loads((Path(__file__).parent/'web/model.json').read_text())
STOP = set('a an the to of for is are was were i my me you your it this that and or in on at with can do how please'.split())
def tokens(text):
    return [x for x in re.findall(r"[a-z0-9]+", text.lower()) if x not in STOP]
class Classifier:
    def __init__(self, examples, default):
        self.default = default
        self.docs = [(label, tokens(text)) for label, texts in examples.items() for text in texts]
        self.idf = {word: math.log((1+len(self.docs))/(1+sum(word in doc for _,doc in self.docs)))+1 for word in set(w for _,doc in self.docs for w in doc)}
        self.vectors = [(label,self.vector(doc)) for label,doc in self.docs]
    def vector(self, words):
        v = {w:n*self.idf[w] for w,n in Counter(words).items() if w in self.idf}
        norm = math.sqrt(sum(x*x for x in v.values())) or 1
        return {w:x/norm for w,x in v.items()}
    def predict(self, text):
        v=self.vector(tokens(text))
        ranked=sorted([(sum(x*doc.get(w,0) for w,x in v.items()), label) for label,doc in self.vectors], reverse=True)
        if not ranked or ranked[0][0] == 0: return self.default,0.0
        score=Counter()
        for similarity,label in ranked[:3]:
            if similarity>0: score[label]+=similarity**2
        label=max(score,key=score.get)
        return label, round(ranked[0][0],2)
CLASSIFIERS = {k:Classifier(MODEL[k],d) for k,d in [('categories','General'),('sentiments','Neutral'),('priorities','Medium')]}
def similarity(a,b):
    x,y=Counter(tokens(a)),Counter(tokens(b))
    den=math.sqrt(sum(v*v for v in x.values())*sum(v*v for v in y.values()))
    return sum(v*y.get(k,0) for k,v in x.items())/den if den else 0
def analyze(title, description, customer, candidates=(), manual_category=None):
    content=title+' '+description
    category,confidence=CLASSIFIERS['categories'].predict(content)
    category=manual_category or category
    sentiment,_=CLASSIFIERS['sentiments'].predict(content)
    priority,_=CLASSIFIERS['priorities'].predict(content)
    if re.search(r'\b(fraud|hacked|breach|stolen card|emergency|production outage|data lost)\b',content,re.I): priority='Urgent'
    keywords=[w for w,_ in Counter(tokens(content)).most_common(6)]
    similar=sorted([{'id':t['id'],'title':t['title'],'score':round(similarity(content,t['title']+' '+t['description']),2)} for t in candidates],key=lambda t:t['score'],reverse=True)
    return {'category':category,'confidence':confidence,'sentiment':sentiment,'priority':priority,'team':MODEL['teams'][category],'keywords':keywords,'similar':[t for t in similar if t['score']>=.38][:3],'suggestion':f"Hi {customer}, thank you for reaching out. I'm sorry about the inconvenience. {MODEL['knowledge'][category]} Thank you for your patience. — SupportFlow team"}
