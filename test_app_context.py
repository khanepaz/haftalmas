
from modules.ai_core.app_context import AppContextProvider


class FakeApp(object):
    
    profile = "steel"
    line_name = "Line-1"
    dataset = object()  



    filtered = [
        {"ys": 300, "uts": 400, "el": 25},
        {"ys": 320, "uts": 420, "el": 30}
    ]

    applied = {
        "grade": "ST12",
        "date_from": None,
        "date_to": None
    }


app = FakeApp()
context = AppContextProvider(app)

print("PROFILE:", context.get_profile())
print("LINE:", context.get_line_name())
print("RECORDS:", context.get_records())
print("FILTERS:", context.get_filters())
print("RECORD COUNT:", len(context.get_records()))
print("ACTIVE DATASET:", context.has_active_dataset())

print("\n--- NO DATASET TEST ---")

app.dataset = None

print("ACTIVE DATASET:", context.has_active_dataset())
print("RECORDS:", context.get_records())
