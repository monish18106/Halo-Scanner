import json
import pandas as pd
from config import Config

def export_json(data,filename):

    path=f"{Config.EXPORT_FOLDER}/{filename}.json"

    with open(path,"w") as f:

        json.dump(data,f)

    return path


def export_excel(data,filename):

    path=f"{Config.EXPORT_FOLDER}/{filename}.xlsx"

    df=pd.DataFrame([data])

    df.to_excel(path,index=False)

    return path