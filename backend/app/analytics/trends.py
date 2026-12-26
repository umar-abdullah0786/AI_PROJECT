from collections import defaultdict,Counter
def describe(vitals,assessments):
    # A correction remains in history but is excluded from descriptive trends.
    corrected={v.corrected_from_id for v in vitals if v.corrected_from_id}
    groups=defaultdict(list)
    for v in vitals:
        if v.id not in corrected:groups[(v.vital_type,v.unit)].append(v)
    output=[]
    for (typ,unit),items in groups.items():
        ordered=sorted(items,key=lambda i:i.measured_at)
        current=ordered[-1];previous=ordered[-2] if len(ordered)>1 else None
        delta=current.value-previous.value if previous else None
        output.append({"vital_type":typ,"unit":unit,"latest":current.value,"previous":previous.value if previous else None,"change":round(delta,3) if delta is not None else None,"percent_change":round(delta/previous.value*100,2) if previous and previous.value else None,"direction":"up" if delta and delta>0 else "down" if delta and delta<0 else "unchanged" if previous else "insufficient_data","points":[{"value":v.value,"measured_at":v.measured_at,"source":v.source} for v in ordered],"note":"A simple comparison, not a medical interpretation."})
    counter=Counter(s for a in assessments for s in a.input_snapshot.get("symptom_ids",[]))
    return {"trends":output,"recurring_symptoms":[{"symptom":s,"count":n} for s,n in counter.most_common()],"limitations":"These are saved readings only. The app cannot predict health changes or a diagnosis."}
