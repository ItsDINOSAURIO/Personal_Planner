"""Idempotent seed data: profile, templates, Sessions A-D, 28 ingredients w/ yield specs, 40 audited records."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone

from backend.core.config import get_settings

NOW_ISO = datetime.now(timezone.utc).isoformat(timespec="seconds")
SEED_PRICE_DATE = "2027-01-01"

DAY_TEMPLATES = [
    {
        "code": "Day1",
        "label": "Day 1 — WFH + Morning Gym",
        "description": "Home office weekday with 06:00 training slot and 8 h sleep window (21:00–05:00).",
        "wake_time": "05:00",
        "sleep_time": "21:00",
        "is_office_day": 0,
        "blocks": [
            ["05:00", "Wake, hydrate and bathroom"],
            ["05:05", "Make bed and open curtains"],
            ["05:10", "Change into gym clothes"],
            ["05:20", "Pack water, keys, phone and gym card"],
            ["05:30", "Check gym bag: towel, lock, headphones"],
            ["05:40", "Shoes on and final bathroom stop"],
            ["05:45", "Leave for gym"],
            ["06:00", "Check in; store belongings in locker"],
            ["06:05", "Warm-up and mobility"],
            ["06:15", "Gym - next training rotation session"],
            ["06:55", "Cool-down, wipe equipment and refill water"],
            ["07:05", "Retrieve items and change if needed"],
            ["07:15", "Travel home"],
            ["07:30", "Put gym items to air; wash hands"],
            ["07:35", "Prepare breakfast"],
            ["07:45", "Eat breakfast"],
            ["07:55", "Wash dishes and wipe kitchen"],
            ["08:00", "Work"],
            ["13:55", "Plate/reheat lunch and step away from desk"],
            ["14:00", "Lunch / meal hour"],
            ["14:30", "Wash dishes; pack leftovers"],
            ["14:40", "10-minute walk or mobility reset"],
            ["14:50", "Refill water and plan afternoon tasks"],
            ["15:00", "Work"],
            ["16:50", "Close tasks and write tomorrow's first step"],
            ["17:00", "Finish work; reset desk and put laundry away"],
            ["17:15", "Quick home reset: dishes, trash or 10-minute tidy"],
            ["17:30", "Hobby or recovery walk"],
            ["18:40", "Prepare clothes, bag and breakfast items for tomorrow"],
            ["18:50", "Set dinner ingredients out; short breathing reset"],
            ["19:00", "Shower and change"],
            ["19:15", "Prepare dinner"],
            ["19:35", "Eat dinner"],
            ["19:50", "Wash dishes; wipe counters and pack leftovers"],
            ["20:00", "Screen-free wind-down: read, journal, stretch or meditate"],
            ["20:30", "Brush teeth; skincare and prepare bedroom"],
            ["20:45", "In bed; lights low and no screens"],
            ["21:00", "Sleep"],
        ],
    },
    {
        "code": "Day2",
        "label": "Day 2 — Office / Recovery Day",
        "description": "In-office weekday with long commute (4.5 h total). No gym; 7.5 h sleep window (21:30–05:00).",
        "wake_time": "05:00",
        "sleep_time": "21:30",
        "is_office_day": 1,
        "blocks": [
            ["05:00", "Wake, hydrate and bathroom"],
            ["05:05", "Make bed and open curtains"],
            ["05:10", "Get dressed and pack work essentials"],
            ["05:15", "Breakfast"],
            ["05:30", "Wash dishes; pack lunch/snack and water"],
            ["05:45", "Teeth, hair and final bathroom stop"],
            ["05:55", "Check keys, card, phone, charger and transport items"],
            ["06:10", "Shoes on; leave-home buffer"],
            ["06:20", "Leave for office"],
            ["08:20", "Arrive, settle desk and plan top 3 tasks"],
            ["08:30", "Work"],
            ["13:55", "Reheat/plate lunch and leave desk"],
            ["14:00", "Lunch / meal hour"],
            ["14:30", "Wash container; 10-minute walk"],
            ["14:40", "Refill water; review afternoon priority"],
            ["14:45", "Work"],
            ["17:45", "Save files, tidy desk and pack belongings"],
            ["18:00", "Leave office / commute"],
            ["20:30", "Arrive home; put keys/bag away and change"],
            ["20:35", "Set out prepped dinner; fill water for tomorrow"],
            ["20:45", "Quick shower"],
            ["21:00", "Reheat/serve dinner"],
            ["21:05", "Eat dinner"],
            ["21:17", "Rinse dish and wipe counter"],
            ["21:22", "Brush teeth; set clothes and bag for morning"],
            ["21:27", "Lights low, in bed"],
            ["21:30", "Sleep"],
        ],
    },
    {
        "code": "Day3",
        "label": "Day 3 — Weekend Prep & Gym",
        "description": "Weekend schedule with 08:00 gym, weekly review, tianguis/grocery run, and 7-day meal prep.",
        "wake_time": "05:00",
        "sleep_time": "21:00",
        "is_office_day": 0,
        "blocks": [
            ["05:00", "Wake, hydrate and bathroom"],
            ["05:05", "Make bed and open curtains"],
            ["05:10", "Get dressed; quick mobility"],
            ["05:15", "Prepare breakfast"],
            ["05:25", "Eat breakfast"],
            ["05:35", "Wash dishes and reset kitchen"],
            ["05:45", "Weekly review: priorities, calendar and habit check"],
            ["06:00", "Organize room/laundry or digital files"],
            ["06:30", "Focused hobby, study or engineering project"],
            ["07:15", "Pack gym bag; water and quick snack if needed"],
            ["07:30", "Leave for gym"],
            ["07:45", "Check in; store belongings in locker"],
            ["07:50", "Warm-up and mobility"],
            ["08:00", "Gym - next training rotation session"],
            ["09:10", "Cool-down; wipe equipment and retrieve items"],
            ["09:30", "Travel home"],
            ["09:45", "Air gym clothes; wash hands and small snack"],
            ["10:00", "Shower/change if needed; reset bathroom"],
            ["10:15", "Write meal plan and grocery list"],
            ["10:30", "Money/admin review"],
            ["10:50", "Travel to groceries / market"],
            ["11:10", "Buy groceries"],
            ["12:00", "Travel home; put groceries away"],
            ["12:20", "Cleaning sprint: floors, surfaces or laundry"],
            ["12:50", "Study, reading or free time"],
            ["13:45", "Set lunch out; wash hands"],
            ["14:00", "Lunch / meal hour"],
            ["14:30", "Wash dishes; clear meal-prep workspace"],
            ["14:45", "Gather containers and ingredients"],
            ["15:00", "Wash/chop produce and start grains/legumes"],
            ["15:30", "Cook proteins and vegetables"],
            ["16:30", "Portion breakfasts and lunches"],
            ["17:00", "Label, refrigerate first meals and freeze later portions"],
            ["17:20", "Wash pans, dishes and counters"],
            ["17:40", "Free time, hobby or recovery walk"],
            ["18:40", "Defrost/set out dinner ingredients; plan Monday"],
            ["19:00", "Shower and change"],
            ["19:15", "Prepare dinner"],
            ["19:35", "Eat dinner"],
            ["19:50", "Wash dishes; kitchen reset"],
            ["20:00", "Screen-free wind-down: read, journal, stretch or meditate"],
            ["20:30", "Brush teeth; prepare room for sleep"],
            ["20:45", "In bed; lights low"],
            ["21:00", "Sleep"],
        ],
    },
]

TRAINING_SESSIONS = [
    {
        "code": "A",
        "sort_order": 1,
        "name": "Lower-body strength",
        "duration_min": 60,
        "focus": "Strength & trunk control",
        "rpe_target": "RPE 6 (4 RIR weeks 1–2; build reps weeks 3–4)",
        "requires_cardio_clearance": 1,
        "requires_cervical_clearance": 0,
        "is_optional": 0,
        "notes": "Rest 2 min after main sets, 60–90 s after accessories. Log load, reps, and symptoms.",
        "items": [
            {"exercise": "Warm-up", "sets_reps": "5–8 min easy bike/walk + 2 light practice sets", "rest": "-", "cervical_alt": None},
            {"exercise": "Leg press or goblet squat", "sets_reps": "4 × 6–8", "rest": "2 min", "cervical_alt": "Leg press 4 × 6–8 (supported back, neutral neck)"},
            {"exercise": "Dumbbell Romanian deadlift", "sets_reps": "3 × 8", "rest": "2 min", "cervical_alt": None},
            {"exercise": "Reverse lunge", "sets_reps": "3 × 8/side", "rest": "90 s", "cervical_alt": None},
            {"exercise": "Dead bug + side plank (optional)", "sets_reps": "2 × 8/side", "rest": "60 s", "cervical_alt": "Supine dead bug 2 × 8/side (feet on floor if needed)"},
        ],
    },
    {
        "code": "B",
        "sort_order": 2,
        "name": "Upper-body strength & posture",
        "duration_min": 60,
        "focus": "Supported upper body & scapular control",
        "rpe_target": "RPE 6 (neutral cervical spine throughout)",
        "requires_cardio_clearance": 1,
        "requires_cervical_clearance": 0,
        "is_optional": 0,
        "notes": "Chest-supported and machine choices minimize spinal/cervical load (PMID:41843416).",
        "items": [
            {"exercise": "Warm-up", "sets_reps": "5–8 min easy cycle + 2 light row sets", "rest": "-", "cervical_alt": None},
            {"exercise": "Chest-supported row", "sets_reps": "4 × 6–8", "rest": "2 min", "cervical_alt": None},
            {"exercise": "Machine chest press", "sets_reps": "4 × 6–8", "rest": "2 min", "cervical_alt": None},
            {"exercise": "Lat pulldown", "sets_reps": "3 × 8–10", "rest": "90 s", "cervical_alt": "Front lat pulldown (no behind-neck)"},
            {"exercise": "Step-up", "sets_reps": "2 × 8/side", "rest": "60 s", "cervical_alt": None},
            {"exercise": "Face pull + Pallof press", "sets_reps": "2 × 12 each", "rest": "60 s", "cervical_alt": "Light cable face pull (no shrugging)"},
        ],
    },
    {
        "code": "C",
        "sort_order": 3,
        "name": "Aerobic base & mobility",
        "duration_min": 50,
        "focus": "Zone 2 talk-test endurance + mobility",
        "rpe_target": "Conversational pace (full sentences possible)",
        "requires_cardio_clearance": 1,
        "requires_cervical_clearance": 0,
        "is_optional": 0,
        "notes": "Keep separated from heavy leg strength to reduce interference (PMID:34757594). Do not turn into intervals until cleared.",
        "items": [
            {"exercise": "Easy jog/walk, bike, rower, or elliptical", "sets_reps": "35–45 min talk-test pace", "rest": "Continuous", "cervical_alt": "Recumbent/upright bike or elliptical"},
            {"exercise": "Ankle, hip flexor, and thoracic mobility", "sets_reps": "10 min gentle flow", "rest": "-", "cervical_alt": None},
        ],
    },
    {
        "code": "D",
        "sort_order": 4,
        "name": "Controlled Hyrox technique",
        "duration_min": 55,
        "focus": "Movement skill & tolerance (not exhaustion)",
        "rpe_target": "RPE 5–7 (finish able to do another round)",
        "requires_cardio_clearance": 1,
        "requires_cervical_clearance": 1,
        "is_optional": 0,
        "notes": "All loaded carries require cervical clearance. Stop for any chest/neck warning signs.",
        "items": [
            {"exercise": "Easy warm-up", "sets_reps": "10 min easy walk/row", "rest": "-", "cervical_alt": None},
            {"exercise": "3 controlled rounds: 500 m row/walk-run", "sets_reps": "3 × 500 m easy", "rest": "2 min/round", "cervical_alt": None},
            {"exercise": "Light sled push or leg press", "sets_reps": "3 × 12 reps", "rest": "-", "cervical_alt": "Light leg press 3 × 12"},
            {"exercise": "Step-ups", "sets_reps": "3 × 12 total", "rest": "-", "cervical_alt": None},
            {"exercise": "Light suitcase carry substitute", "sets_reps": "3 × 250 m very light", "rest": "2 min", "cervical_alt": "Skip carry; replace with easy flat walk"},
        ],
    },
    {
        "code": "OPT",
        "sort_order": 5,
        "name": "Optional enjoyable movement",
        "duration_min": 45,
        "focus": "Leisure-time movement for mental wellbeing",
        "rpe_target": "Easy & enjoyable",
        "requires_cardio_clearance": 0,
        "requires_cervical_clearance": 0,
        "is_optional": 1,
        "notes": "Skip first if sleep, stress, or symptoms are poor. Personally chosen leisure movement supports mental health (PMID:36737260).",
        "items": [
            {"exercise": "Long walk, gentle flexibility/yoga, or cleared recreational sport", "sets_reps": "30–60 min + 15 min stretch", "rest": "-", "cervical_alt": "Easy outdoor walk + gentle mobility"},
        ],
    },
]

EXERCISES = [
    ("goblet-squat", "Goblet squat", "Lower body", "Hold one dumbbell vertically at chest, feet shoulder-width, toes slightly out.", "Sit hips down between feet; knees track over toes; push floor away to stand.", "Inhale down gently, exhale while standing.", "Rounded lower back, knees collapsing inward, looking up/down with neck.", 0, 0, "https://www.acefitness.org/resources/everyone/exercise-library/362/goblet-squat/", ["A"]),
    ("leg-press", "Leg press", "Lower body", "Seat so lower back stays fully against pad; feet mid-platform, shoulder-width.", "Unlock handles, lower until pelvis wants to tuck, press through whole foot without locking knees.", "Continuous steady breathing; never hold breath.", "Lifting hips, locking knees, excessive depth.", 1, 0, None, ["A", "D"]),
    ("db-rdl", "Dumbbell Romanian deadlift", "Lower body", "Dumbbells at thighs, soft knees, ribs stacked over pelvis.", "Push hips back while weights trace close to legs; stop at hamstring stretch with neutral spine.", "Inhale hinge, exhale stand.", "Squatting it, reaching forward, rounding back, shrugging neck.", 1, 0, "https://www.acefitness.org/resources/everyone/exercise-library/127/single-arm-single-leg-romanian-dead-lift/", ["A"]),
    ("reverse-lunge", "Reverse lunge", "Lower body", "Tall stance, hands on hips or light dumbbells at sides.", "Step one foot back softly, lower straight down, drive through front whole foot to return.", "Steady exhale on ascent.", "Knee wobble inward, tightrope stance, torso collapse.", 1, 0, "https://www.acefitness.org/resources/everyone/exercise-library/319/reverse-lunge/", ["A"]),
    ("dead-bug", "Dead bug", "Trunk / Core", "Face-up, knees/hips at 90°, arms up; gently keep lower back neutral.", "Slowly extend opposite arm and leg only as far as back stays flat; alternate.", "Exhale softly on extension.", "Arching, rushing, pulling neck. Easier: feet on floor.", 1, 1, "https://www.acefitness.org/resources/everyone/exercise-library/147/supine-dead-bug/", ["A"]),
    ("chest-supported-row", "Chest-supported row", "Upper pull", "Chest against incline bench/machine pad, neck long, feet planted.", "Pull elbows toward back pockets; pause, lower under control.", "Exhale on pull, inhale on return.", "Shrugging, craning neck, swinging torso.", 1, 0, None, ["B"]),
    ("machine-chest-press", "Machine chest press", "Upper push", "Handles at mid-chest; shoulder blades lightly back and down; feet firm.", "Press smoothly without locking elbows; return controlled.", "Exhale press, inhale return; no Valsalva.", "90° flared elbows, bouncing, breath-holding.", 1, 0, None, ["B"]),
    ("lat-pulldown", "Lat pulldown", "Upper pull", "Thighs secured, hands just wider than shoulders, torso tall with slight lean.", "Pull elbows down toward ribs to upper chest; control ascent.", "Exhale pull down.", "Behind-neck pulling, swinging, shrugging.", 1, 0, "https://www.acefitness.org/resources/everyone/exercise-library/158/seated-lat-pulldown/", ["B"]),
    ("step-up", "Step-up", "Lower body", "Box low enough to keep working foot flat.", "Full foot on box, drive through working leg to stand tall, lower slowly.", "Steady exhale driving up.", "Pushing hard off trailing foot, knee collapse, twisting pelvis.", 1, 0, None, ["B", "D"]),
    ("face-pull", "Face pull", "Posture / Shoulder", "Cable rope at eye height; staggered stable stance.", "Pull rope toward eyebrows while separating ends; shoulders down.", "Steady continuous breath.", "Arching lower back, shrugging, pulling to chest.", 1, 0, None, ["B"]),
    ("pallof-press", "Pallof press", "Trunk / Core", "Cable/band at chest height, sideways to anchor, hands at sternum.", "Press straight out, pause without torso rotation, return slowly.", "Exhale softly on press.", "Twisting toward anchor, rib flare, breath-holding.", 1, 1, None, ["B"]),
    ("sled-suitcase", "Sled push & suitcase carry", "Hyrox skills", "Sled: hands high, forward lean. Carry: light dumbbell at side, tall posture.", "Sled: short purposeful steps. Carry: walk tall without leaning.", "Steady rhythmic exhale.", "Never carry heavy enough to provoke neck pain or chest symptoms.", 0, 0, None, ["D"]),
]

# Format: (slug, name, name_es, category, tier, unit, kcal, prot, carb, fat, fib, serving, notes, price_mxn, source_name,
#          measurement_basis, yield_factor, min_g, max_g, step_g, allowed_slots)
INGREDIENTS = [
    # --- PROTEINS ---
    ("eggs-white", "White eggs (bulk)", "Huevo blanco", "protein", "cheap", "kg", 143, 12.6, 0.7, 9.5, 0.0, 150, "Approx. 16 eggs/kg. Staple morning protein.", 44.0, "tianguis / central_abasto", "ready", 1.0, 50, 280, 10, ["breakfast", "dinner"]),
    ("chicken-thigh-bone", "Chicken thigh (bone-in)", "Muslo de pollo con hueso", "protein", "cheap", "kg", 177, 17.3, 0.0, 11.7, 0.0, 180, "Affordable, juicy for 7-day meal prep (edible ~75% of purchase).", 62.0, "tianguis / mercado", "cooked", 0.75, 100, 280, 10, ["lunch", "dinner"]),
    ("pinto-beans-dry", "Beans (pinto/black, cooked)", "Frijol negro/pinto", "protein", "cheap", "kg", 127, 8.7, 22.8, 0.5, 6.4, 150, "Macros cooked; 1 kg dry yields ~2.5 kg cooked.", 28.0, "tianguis / central_abasto", "cooked", 2.5, 80, 300, 10, ["breakfast", "lunch", "dinner"]),
    ("canned-tuna-water", "Canned tuna in water", "Atún en agua", "protein", "medium", "kg", 116, 25.5, 0.0, 0.8, 0.0, 140, "Drained weight basis (~MXN 20–24 per 100g drained).", 195.0, "supermarket", "ready", 1.0, 80, 260, 10, ["lunch", "dinner", "snack"]),
    ("chicken-breast", "Chicken breast (boneless)", "Pechuga de pollo sin hueso", "protein", "medium", "kg", 165, 31.0, 0.0, 3.6, 0.0, 160, "Lean high-protein anchor; raw-to-cooked yield ~0.78.", 105.0, "mercado / central_abasto", "cooked", 0.78, 80, 260, 10, ["lunch", "dinner"]),
    ("ground-beef-90", "Lean ground beef (90/10)", "Carne molida magra", "protein", "medium", "kg", 176, 20.0, 0.0, 10.0, 0.0, 160, "Iron & B12 source; raw-to-cooked yield ~0.80.", 185.0, "mercado / carnicería", "cooked", 0.80, 80, 240, 10, ["lunch", "dinner"]),
    ("salmon-fillet", "Salmon fillet", "Filete de salmón", "protein", "expensive", "kg", 208, 20.4, 0.0, 13.4, 0.0, 150, "Rich in omega-3 EPA/DHA; raw-to-cooked yield ~0.82.", 390.0, "supermarket", "cooked", 0.82, 80, 220, 10, ["lunch", "dinner"]),
    ("ribeye-sirloin", "Top sirloin / Arrachera", "Arrachera / Sirloin", "protein", "expensive", "kg", 190, 27.0, 0.0, 8.5, 0.0, 150, "Premium lean beef cut; raw-to-cooked yield ~0.78.", 310.0, "supermarket", "cooked", 0.78, 80, 240, 10, ["lunch", "dinner"]),
    ("whey-isolate", "Whey protein isolate", "Proteína whey aislada", "protein", "expensive", "kg", 370, 84.0, 4.0, 1.5, 0.0, 35, "Fast convenience scoop (~MXN 24/serving).", 680.0, "supplement_store", "dry", 1.0, 20, 60, 5, ["breakfast", "snack"]),

    # --- CARBS ---
    ("white-rice-bulk", "Bulk white rice (cooked)", "Arroz blanco a granel", "carb", "cheap", "kg", 130, 2.7, 28.0, 0.3, 0.4, 200, "Cooked macros; 1 kg dry rice yields ~2.8 kg cooked.", 20.0, "tianguis / central_abasto", "cooked", 2.8, 80, 350, 10, ["lunch", "dinner"]),
    ("rolled-oats-bulk", "Bulk rolled oats (dry)", "Avena en hojuelas a granel", "carb", "cheap", "kg", 389, 16.9, 66.3, 6.9, 10.6, 65, "Dry weight basis. High soluble fiber breakfast base.", 28.0, "tianguis / mercado", "dry", 1.0, 30, 120, 5, ["breakfast", "snack"]),
    ("corn-tortillas", "Fresh corn tortillas", "Tortillas de maíz", "carb", "cheap", "kg", 218, 5.7, 44.6, 2.9, 6.3, 90, "Approx. 30 g per tortilla. Local tortillería reference.", 23.0, "tortillería", "ready", 1.0, 30, 180, 15, ["breakfast", "lunch", "dinner"]),
    ("potatoes-white", "Potatoes (cooked)", "Papa blanca", "carb", "medium", "kg", 77, 2.0, 17.5, 0.1, 2.2, 220, "High satiety carb option.", 26.0, "mercado", "cooked", 0.90, 100, 380, 10, ["breakfast", "lunch", "dinner"]),
    ("whole-wheat-pasta", "Whole-wheat pasta (cooked)", "Pasta integral", "carb", "medium", "kg", 124, 5.3, 26.5, 0.5, 4.0, 180, "Cooked macros; 1 kg dry yields ~2.4 kg cooked.", 58.0, "supermarket", "cooked", 2.4, 80, 300, 10, ["lunch", "dinner"]),
    ("quinoa", "Quinoa (cooked)", "Quinoa", "carb", "expensive", "kg", 120, 4.4, 21.3, 1.9, 2.8, 170, "Cooked macros; 1 kg dry yields ~2.9 kg cooked.", 145.0, "supermarket", "cooked", 2.9, 80, 280, 10, ["breakfast", "lunch", "dinner"]),
    ("basmati-rice", "Imported basmati rice (cooked)", "Arroz basmati", "carb", "expensive", "kg", 130, 2.7, 28.0, 0.3, 0.5, 190, "Cooked macros; 1 kg dry yields ~2.8 kg cooked.", 95.0, "supermarket", "cooked", 2.8, 80, 320, 10, ["lunch", "dinner"]),

    # --- PRODUCE ---
    ("seasonal-veggies", "Seasonal mercado veggies", "Verdura de temporada (tianguis)", "produce", "cheap", "kg", 30, 1.6, 5.5, 0.2, 2.6, 180, "Nopales, calabacita, carrot, chayote from tianguis.", 24.0, "tianguis", "ready", 0.90, 80, 320, 10, ["lunch", "dinner"]),
    ("banana-local", "Banana", "Plátano tabasco", "produce", "cheap", "kg", 89, 1.1, 22.8, 0.3, 2.6, 120, "Easy pre/post-gym carb & potassium (peel ~15%).", 22.0, "tianguis / central_abasto", "ready", 0.85, 60, 200, 10, ["breakfast", "snack"]),
    ("broccoli-fresh", "Broccoli", "Brócoli", "produce", "medium", "kg", 34, 2.8, 6.6, 0.4, 2.6, 160, "Cruciferous fiber & micronutrients.", 42.0, "mercado", "ready", 0.85, 80, 280, 10, ["lunch", "dinner"]),
    ("spinach-bag", "Washed spinach / greens", "Espinaca lavada", "produce", "medium", "kg", 23, 2.9, 3.6, 0.4, 2.2, 80, "Convenient office-week greens.", 75.0, "supermarket", "ready", 1.0, 40, 180, 10, ["breakfast", "lunch", "dinner", "snack"]),
    ("berries-mix", "Fresh berries", "Frutos rojos frescos", "produce", "expensive", "kg", 57, 0.7, 14.5, 0.3, 2.4, 100, "High antioxidant fruit.", 195.0, "supermarket", "ready", 1.0, 50, 180, 10, ["breakfast", "snack"]),
    ("asparagus", "Asparagus", "Espárragos", "produce", "expensive", "kg", 20, 2.2, 3.9, 0.1, 2.1, 130, "Tender green vegetable.", 165.0, "supermarket", "ready", 0.85, 70, 240, 10, ["lunch", "dinner"]),

    # --- DAIRY / SNACK BASE ---
    ("milk-whole", "Regular milk", "Leche entera", "dairy", "cheap", "L", 61, 3.2, 4.8, 3.3, 0.0, 250, "Budget protein & calcium.", 27.0, "tianguis / supermarket", "ready", 1.0, 120, 400, 10, ["breakfast", "snack"]),
    ("yogurt-greek-plain", "Plain Greek yogurt", "Yogur griego natural sin azúcar", "dairy", "medium", "kg", 73, 10.0, 3.6, 2.0, 0.0, 200, "High protein snack/breakfast base.", 98.0, "supermarket", "ready", 1.0, 100, 320, 10, ["breakfast", "snack"]),
    ("cottage-cheese-sky", "Skyr / high-protein yogurt", "Skyr / yogur alto en proteína", "dairy", "expensive", "kg", 65, 11.0, 4.0, 0.3, 0.0, 200, "Ultra-lean dairy protein.", 165.0, "supermarket", "ready", 1.0, 100, 320, 10, ["breakfast", "snack"]),

    # --- HEALTHY FATS ---
    ("peanuts-natural", "Peanuts (bulk)", "Cacahuate natural a granel", "fat", "cheap", "kg", 567, 25.8, 16.1, 49.2, 8.5, 25, "Cheap calories + protein + fiber.", 76.0, "tianguis / mercado", "ready", 1.0, 10, 50, 5, ["breakfast", "snack", "lunch"]),
    ("avocado-hass", "Hass avocado", "Aguacate Hass", "fat", "medium", "kg", 160, 2.0, 8.5, 14.7, 6.7, 60, "Monounsaturated fats + potassium & fiber (pit/peel ~25%).", 82.0, "mercado", "ready", 0.75, 30, 140, 10, ["breakfast", "lunch", "dinner"]),
    ("extra-virgin-olive", "Almonds / EVOO blend", "Almendras / aceite de oliva", "fat", "expensive", "kg", 579, 21.2, 21.6, 49.9, 12.5, 25, "Premium nutrient-dense fat source.", 260.0, "supermarket", "ready", 1.0, 10, 45, 5, ["breakfast", "snack", "lunch"]),
]

MEAL_TEMPLATES = [
    {
        "slug": "breakfast-power-oats",
        "slot": "breakfast",
        "name": "Power Breakfast Bowl",
        "prep_note": "Prep oats overnight or cook 5 min after morning gym. Target ~25% daily calories & ~35–45 g protein.",
        "components": [
            {"category": "carb", "grams": 65},
            {"category": "dairy", "grams": 220},
            {"category": "produce", "grams": 110},
            {"category": "protein", "grams": 150},
        ],
    },
    {
        "slug": "lunch-prep-bowl",
        "slot": "lunch",
        "name": "Recomposition Prep Bowl",
        "prep_note": "Core 7-day prep meal (refrigerate 3–4 days, freeze later portions).",
        "components": [
            {"category": "protein", "grams": 180},
            {"category": "carb", "grams": 200},
            {"category": "produce", "grams": 180},
            {"category": "fat", "grams": 40},
        ],
    },
    {
        "slug": "dinner-recovery-plate",
        "slot": "dinner",
        "name": "Balanced Recovery Dinner",
        "prep_note": "Quick reheat on Day 2 office nights; fresh assembly on Day 1/3.",
        "components": [
            {"category": "protein", "grams": 170},
            {"category": "carb", "grams": 180},
            {"category": "produce", "grams": 180},
        ],
    },
    {
        "slug": "snack-protein-bridge",
        "slot": "snack",
        "name": "Afternoon Protein & Fiber Snack",
        "prep_note": "Portable office container to balance 4 even protein feedings.",
        "components": [
            {"category": "dairy", "grams": 200},
            {"category": "produce", "grams": 100},
            {"category": "fat", "grams": 20},
        ],
    },
]

RESEARCH_RECORDS = [
    ("nutrition", 1, "Effect of resistance exercise on body composition, muscle strength and cardiometabolic health during dietary weight loss", "Binmahfoz et al., 2025", "40909191", "10.1136/bmjsem-2024-002363", "https://pubmed.ncbi.nlm.nih.gov/40909191/", "meta-analysis", "verified", "Confirmed PMID & findings: RT preserves fat-free mass, enhances fat loss, and boosts strength during dieting without changing total scale loss rate.", "adaptive_nutrition", "Resistance training shifts weight loss quality toward fat mass while protecting lean tissue."),
    ("nutrition", 2, "Energy deficiency impairs resistance training gains in lean mass but not strength", "Murphy & Koehler, 2022", "34623696", None, "https://pubmed.ncbi.nlm.nih.gov/34623696/", "meta-analysis", "verified", "Confirmed PMID. Quantitative threshold: deficits > ~500 kcal/day prevent meaningful lean mass gains.", "adaptive_nutrition", "Cap energy deficit at ≤500 kcal/day to protect recomposition."),
    ("nutrition", 3, "Synergistic effect of increased total protein intake and strength training on muscle strength", "Tagawa et al., 2022", "36057893", None, "https://pubmed.ncbi.nlm.nih.gov/36057893/", "meta-analysis", "verified", "Confirmed PMID. Strength rose 0.72% per +0.1 g/kg/d up to ~1.5 g/kg/day plateau. HTML uses 1.8 g/kg (160g) as higher practical target.", "protein_target", "Protein works synergistically with RT; strength benefit plateaus near 1.5 g/kg/day."),
    ("nutrition", 4, "The impact of dietary fiber consumption on human health: An umbrella review of 17.1M individuals", "Veronese et al., 2025", "40651334", None, "https://pubmed.ncbi.nlm.nih.gov/40651334/", "umbrella", "verified", "Confirmed PMID. 29/38 outcomes inversely associated; Class I for CVD mortality, pancreatic cancer, diverticular disease.", "fiber_target", "Broad cardiometabolic protection reinforces 25–35 g/day fiber."),
    ("nutrition", 5, "Role of dietary fibres in cardiometabolic diseases", "Dahm et al., 2024", "38836788", "10.1097/MCO.0000000000001047", "https://pubmed.ncbi.nlm.nih.gov/38836788/", "systematic-review", "verified", "Confirmed PMID & authors. Emphasizes fiber diversity (soluble + insoluble).", "fiber_target", "Combine oats, legumes, vegetables, and fruit for fiber diversity."),
    ("nutrition", 6, "Protein intake and body weight, fat mass and waist circumference: German Nutrition Society umbrella review", "DGE Umbrella Review, 2023", "37794213", None, "https://pubmed.ncbi.nlm.nih.gov/37794213/", "umbrella", "verified", "Confirmed PMID. Isoenergetic higher protein does not reduce fat mass; hypoenergetic certainty rated insufficient.", "protein_target", "Total energy balance and adherence still govern fat loss."),
    ("nutrition", 7, "Dietary protein during caloric restriction in resistance trained lean athletes", "Helms et al., 2014", "24092765", "10.1123/ijsnem.2013-0054", "https://pubmed.ncbi.nlm.nih.gov/24092765/", "systematic-review", "verified", "Confirmed PMID & 2.3–3.1 g/kg FFM recommendation; applies to lean athletes, not directly transferable to general recomposition.", "protein_target", "Athlete-level protein upper bounds are not required at 89 kg baseline."),
    ("nutrition", 8, "Moderators of resistance training effects in overweight and obese adults", "Lopez et al., 2022", "35977113", None, "https://pubmed.ncbi.nlm.nih.gov/35977113/", "meta-analysis", "verified", "Confirmed PMID. Mean −1.6 kg fat mass, +0.8 kg lean mass; younger adults gain more lean mass.", "training_rotation", "RT meaningfully improves body composition across wide dosages."),
    ("nutrition", 9, "Exercise training in addition to energy restriction on functional capacities in obese adults", "Miller et al., 2013", "24409219", None, "https://pubmed.ncbi.nlm.nih.gov/24409219/", "systematic-review", "verified", "Confirmed PMID (PMC3884087). Combining exercise with diet improves fitness, strength & lean retention vs diet alone.", "training_rotation", "Diet + structured training outperforms diet alone."),
    ("nutrition", 10, "Lean mass sparing in resistance-trained athletes during caloric restriction: the role of RT volume", "Roth, Schoenfeld & Behringer, 2022", "35146569", "10.1007/s00421-022-04896-5", "https://pubmed.ncbi.nlm.nih.gov/35146569/", "systematic-review", "verified", "Confirmed exact PMID & DOI (Eur J Appl Physiol 122(5):1129–1151). Moderate volume is effective; excessive volume isn't uniquely protective.", "training_rotation", "3–4 sets per exercise is sufficient during recomposition."),
    ("biomechanics-strength", 1, "ACSM Position Stand: Resistance Training Prescription in Healthy Adults (Overview of Reviews)", "Currier et al., 2025/26", "41843416", None, "https://pubmed.ncbi.nlm.nih.gov/41843416/", "umbrella", "verified", "Confirmed PMID (137 SRs, >30k participants). Equipment type (free weights vs machines) showed minimal difference in primary outcomes.", "safety_gate", "Supports using leg press & chest-supported machines to protect cervical spine."),
    ("biomechanics-strength", 2, "Resistance training prescription for muscle strength and hypertrophy: Bayesian network meta-analysis", "Currier et al., 2023", "37414459", "10.1136/bjsports-2023-106807", "https://pubmed.ncbi.nlm.nih.gov/37414459/", "meta-analysis", "verified", "Confirmed PMID (PMC10579494). Multiset higher-load ranked best for strength; multiset 2x/wk best for hypertrophy.", "training_rotation", "Multiple sets ≥2x/week drive strength & hypertrophy."),
    ("biomechanics-strength", 3, "A Biomechanical Review of the Squat Exercise: Implications for Clinical Practice", "Straub & Powers, 2024", "38576836", "10.26603/001c.94600", "https://pubmed.ncbi.nlm.nih.gov/38576836/", "systematic-review", "verified", "Confirmed PMID (PMC10987311). Stance, depth & trunk lean shift hip vs knee moments.", "exercise_library", "Customize squat/leg-press variation to joint comfort & neutral neck."),
    ("biomechanics-strength", 4, "Effects of Squat Exercise Variations on Lower Limb Biomechanics and Functional Outcomes", "Alqahtani & Almalki, 2026", "43028583", "10.3390/healthcare14213561", "https://pubmed.ncbi.nlm.nih.gov/43028583/", "systematic-review", "verified", "Confirmed PMID (PMC13763054, 24 studies). Predominantly acute cross-sectional data.", "exercise_library", "Use controlled ROM; no single squat variation is universally superior."),
    ("biomechanics-strength", 5, "Concurrent Strength and Endurance Training: Impact of Sex and Training Status", "van der Zwaard et al., 2023", "37847373", "10.1007/s40279-023-01943-9", "https://pubmed.ncbi.nlm.nih.gov/37847373/", "meta-analysis", "verified", "Confirmed PMID. Lower-body strength interference observed in males across included trials.", "training_rotation", "Separate lower-body strength (A) and long aerobic sessions (C)."),
    ("biomechanics-strength", 6, "Compatibility of Concurrent Aerobic and Strength Training for Muscle Size and Function", "Schumann et al., 2022", "34757594", None, "https://pubmed.ncbi.nlm.nih.gov/34757594/", "meta-analysis", "verified", "Confirmed PMID. Hypertrophy/max strength compatible; explosive power blunted when same-session (<3h gap).", "training_rotation", "Avoid combining heavy strength and hard endurance in the same slot."),
    ("biomechanics-strength", 7, "Effects of Concurrent Training on 1RM and VO2 in Adults", "Silva et al., 2021", "34638141", "10.1055/a-1506-3007", "https://pubmed.ncbi.nlm.nih.gov/34638141/", "meta-analysis", "verified", "Confirmed PMID. Broad concurrent programs show comparable 1RM and VO2 gains.", "training_rotation", "Strength + aerobic base can progress together in Hyrox prep."),
    ("biomechanics-strength", 8, "Comparative efficacy of concurrent training types on lower limb strength and hypertrophy", "Network Meta-Analysis, 2024", "38187085", None, "https://pubmed.ncbi.nlm.nih.gov/38187085/", "meta-analysis", "verified", "Confirmed PMID. Modality matters (cycling vs running, HIIT vs continuous).", "training_rotation", "Use bike/elliptical as low-impact aerobic options when needed."),
    ("biomechanics-strength", 9, "Overview of reviews for effectiveness of exercise-based interventions for neck pain", "Disability & Rehabilitation, 2026", "42319264", None, "https://pubmed.ncbi.nlm.nih.gov/42319264/", "umbrella", "verified", "Confirmed PMID (52 SRs). DNF endurance & upper-quarter strengthening help pain/disability; no single winner.", "safety_gate", "Prioritize gentle posture work while seeking clinical cervical assessment."),
    ("biomechanics-strength", 10, "AHA physical activity plan & cardiac warning signs", "American Heart Association", None, None, "https://www.heart.org/en/health-topics/cardiac-rehab/getting-physically-active/develop-a-physical-activity-plan-for-you", "clinical-guide", "verified", "Confirmed AHA guidance: stop immediately for chest pressure/pain, upper-body pain, shortness of breath, cold sweat, or faintness.", "safety_gate", "Hard safety gate before any moderate/heavy exertion."),
    ("sleep-recovery", 1, "Effects of Acute Sleep Loss on Physical Performance: Systematic and Meta-Analytical Review", "Craven et al., 2022", "35708888", "10.1007/s40279-022-01706-y", "https://pubmed.ncbi.nlm.nih.gov/35708888/", "meta-analysis", "verified", "Confirmed PMID. Avg −7.56% drop with ≤6h sleep; PM worse than AM (~0.4%/hr awake).", "sleep_readiness", "If sleep ≤6h, downgrade workout intensity or keep easy morning-only."),
    ("sleep-recovery", 2, "The Impact of Sleep Interventions on Athletic Performance", "Cunha et al., 2023", "37462808", "10.1186/s40798-023-00599-z", "https://pubmed.ncbi.nlm.nih.gov/37462808/", "systematic-review", "verified", "Confirmed PMID (PMC10354314). Sleep extension & naps most effective; hygiene education alone weaker.", "sleep_readiness", "Protect total sleep opportunity rather than relying only on checklists."),
    ("sleep-recovery", 3, "Sleep extension in athletes: what we know so far", "da Silva Ferreira et al., 2021", "33352457", "10.1016/j.sleep.2020.11.028", "https://pubmed.ncbi.nlm.nih.gov/33352457/", "systematic-review", "verified", "Confirmed PMID. 26–106 min extra sleep showed promising but small/biased trials.", "sleep_readiness", "Preserve 8h window on Day 1/3 whenever possible."),
    ("sleep-recovery", 4, "Implications of sleep loss or sleep deprivation on muscle strength", "Tulasiram et al., 2025", "40663194", "10.1007/s11325-025-03413-0", "https://pubmed.ncbi.nlm.nih.gov/40663194/", "systematic-review", "verified", "Confirmed PMID (13 studies). Sleep deprivation impairs strength, power & neuromuscular output.", "sleep_readiness", "Flag heavy sessions after poor sleep logs."),
    ("sleep-recovery", 5, "How much does sleep deprivation impair endurance performance?", "Lopes et al., 2023", "36472094", None, "https://pubmed.ncbi.nlm.nih.gov/36472094/", "meta-analysis", "verified", "Confirmed PMID (31 studies). Moderate negative effect (SMD −0.52), worse for >30 min sessions.", "sleep_readiness", "Shorten Session C/D if sleep-restricted."),
    ("sleep-recovery", 6, "The Impact of Sleep Duration on Performance Among Competitive Athletes", "Lastella et al., 2018", "29944513", None, "https://pubmed.ncbi.nlm.nih.gov/29944513/", "systematic-review", "verified", "Confirmed PMID (19 studies). Chronic sleep manipulation matters more than 1 night.", "sleep_readiness", "Track multi-day sleep trend, not only single nights."),
    ("sleep-recovery", 7, "Daytime Napping Following Normal Night-Time Sleep on Physical Performance", "Boukhris et al., 2024", "37700141", None, "https://pubmed.ncbi.nlm.nih.gov/37700141/", "meta-analysis", "verified", "Confirmed PMID. Naps help some outcomes/fatigue; optional recovery tool.", "sleep_readiness", "Short naps optional on low-energy weekends."),
    ("sleep-recovery", 8, "Recommended Amount of Sleep for a Healthy Adult: AASM/SRS Joint Consensus", "Watson, Badr et al., 2015", "26039963", None, "https://pubmed.ncbi.nlm.nih.gov/26039963/", "consensus", "corrected", "Previously a search lead; now verified! Primary PMID:26039963 (companion methodology: PMID:26194576). Recommends ≥7 h/night.", "schedule_health", "Day 2 (7.5 h) meets minimum; Day 1/3 (8 h) optimal."),
    ("sleep-recovery", 9, "Physical activity, athletic performance, and recovery: The role of sleep", "Geoffroy, 2026", "41963169", None, "https://pubmed.ncbi.nlm.nih.gov/41963169/", "systematic-review", "verified", "Confirmed PMID (L'Encéphale narrative review). ≥150 min/wk exercise improves sleep & reduces insomnia.", "sleep_readiness", "Reinforces consistent moderate movement + bedtime protection."),
    ("sleep-recovery", 10, "Physical activity, sleep and affective wellbeing on the following day (experience sampling)", "Hachenberger, Li & Lemola, 2023", "36116773", None, "https://pubmed.ncbi.nlm.nih.gov/36116773/", "observational", "verified", "Previously unassessed; now verified! Young adults 18–25 (exact match for age 23). PA before 14:00 linked to longer sleep; moderate PA linked to better sleep quality in males.", "schedule_health", "Strongly supports scheduling gym at 06:00 (Day 1) / 08:00 (Day 3)."),
    ("leisure-scheduling", 1, "Domain-specific physical activity and mental health (3.3M sample)", "Teychenne et al., 2025/26", "40903203", "10.1136/bjsports-2025-109806", "https://pubmed.ncbi.nlm.nih.gov/40903203/", "meta-analysis", "verified", "Confirmed PMID (372 studies, 3.3M people). Leisure, transport & household PA positive; occupational PA paradox.", "schedule_health", "Separate leisure movement from work/commute obligations."),
    ("leisure-scheduling", 2, "Optimising physical activity for mental health and wellbeing: Joint consensus", "Vella, Aidman, Teychenne et al., 2023", "36737260", None, "https://pubmed.ncbi.nlm.nih.gov/36737260/", "consensus", "verified", "Confirmed PMID. Prioritize enjoyment, autonomy, social connection & outdoor/natural environments.", "schedule_health", "Keep Optional Session 5 & hobbies self-selected and enjoyable."),
    ("leisure-scheduling", 3, "Within-person association between daily physical activity, sedentary time and subjective wellbeing", "Intensive longitudinal meta-analysis, 2025/26", "41324979", None, "https://pubmed.ncbi.nlm.nih.gov/41324979/", "meta-analysis", "verified", "Confirmed PMID (76 studies). PA r=+0.13, sedentary r=−0.19 with daily wellbeing.", "schedule_health", "Keep midday 10-min walk breaks on WFH & office days."),
    ("leisure-scheduling", 4, "Physical activity for mental health disorders umbrella review (listed in sources.md)", "Unverified entry, 2025", "40812042", None, "https://pubmed.ncbi.nlm.nih.gov/40812042/", "umbrella", "unverified-pmid", "AUDIT FLAG: PMID 40812042 does NOT resolve in PubMed. Likely a typo — do not cite until replaced with a verified PMID (e.g., World Psychiatry 2025 meta-review).", "", "Excluded from active rules engine until PMID is verified."),
    ("leisure-scheduling", 5, "Physical activity and mental health: best-evidence synthesis of mediators & moderators", "White, Vella, Biddle et al., 2024", "39609855", "10.1186/s12966-024-01676-6", "https://pubmed.ncbi.nlm.nih.gov/39609855/", "systematic-review", "verified", "Confirmed PMID (PMC11603721, 247 studies). 12 strong mediators incl. self-efficacy, social connection, fatigue.", "schedule_health", "Track mood/fatigue & favor sustainable self-efficacy."),
    ("leisure-scheduling", 6, "Domain-Specific Physical Activity and Mental Health: A Meta-Analysis", "White et al., 2017", "28153647", "10.1016/j.amepre.2016.12.008", "https://pubmed.ncbi.nlm.nih.gov/28153647/", "meta-analysis", "verified", "Confirmed PMID (648k participants). Leisure & transport PA r=.13.", "schedule_health", "Foundational basis for leisure-first movement."),
    ("leisure-scheduling", 7, "Reallocating time between physical activity and sedentary behavior on depression risk", "Wang et al., 2025", "40370399", "10.3389/fpsyg.2025.1505061", "https://pubmed.ncbi.nlm.nih.gov/40370399/", "meta-analysis", "verified", "Confirmed PMID (PMC12075196, 27 studies, 702k people). Swapping 30–60 min SB→PA lowers depression risk.", "schedule_health", "Encourage 30–60 min daily transition from sitting to walking/hobby."),
    ("leisure-scheduling", 8, "Adolescent traditional leisure time activities & later psychiatric morbidity", "Timonen et al., 2025", "40791916", "10.2478/sjcapp-2025-0009", "https://pubmed.ncbi.nlm.nih.gov/40791916/", "systematic-review", "verified-with-note", "Confirmed PMID (PMC12337255). Adolescent cohort — indirect applicability for 23yo adult.", "", "Low direct weight; contextual leisure evidence only."),
    ("leisure-scheduling", 9, "Up for Debate: Does Regular Physical Activity Really Improve Mental Health?", "Bustamante et al., 2024/25", "39696764", "10.1249/MSS.0000000000003636", "https://pubmed.ncbi.nlm.nih.gov/39696764/", "systematic-review", "verified", "Confirmed PMID (ACSM colloquium). Notes effect sizes may be smaller without disorders and cautions against overclaiming.", "", "Keep planner tone realistic and avoid medicalizing hobbies."),
    ("leisure-scheduling", 10, "Meta-analytic review of employee time management behaviors", "Bedi & Sass, 2023", "36579835", "10.1080/00224545.2022.2159302", "https://pubmed.ncbi.nlm.nih.gov/36579835/", "meta-analysis", "verified", "Confirmed PMID. Perceived control over time reduces stress/burnout & boosts satisfaction beyond conscientiousness.", "schedule_health", "Keep time-blocks flexible and adaptable rather than rigidly over-scheduled."),
]


def seed_db(conn: sqlite3.Connection) -> None:
    settings = get_settings()

    conn.execute(
        """
        INSERT OR IGNORE INTO user_profile
        (id, name, age, sex, height_cm, weight_kg, target_bf_min, target_bf_max,
         location, timezone, baseline_kcal, protein_g_per_kg, fiber_min_g, fiber_max_g,
         water_min_l, water_max_l, creatine_enabled, updated_at)
        VALUES (1, 'Personal Profile', 23, 'male', 178, 89, 17, 20,
                'Estado de México', 'America/Mexico_City', 2450, 1.8, 25, 35,
                2.0, 3.0, 0, ?)
        """,
        (NOW_ISO,),
    )

    conn.execute(
        """
        INSERT OR IGNORE INTO clearance_status
        (id, cardio_cleared, cervical_cleared, last_clinical_review, notes, updated_at)
        VALUES (1, 0, 0, NULL,
                'Pending clinician review for exertional chest symptoms and physiotherapy/medical review for cervical pain.',
                ?)
        """,
        (NOW_ISO,),
    )

    conn.execute(
        """
        INSERT OR IGNORE INTO data_policies
        (id, raw_checkin_retention_days, raw_price_retention_days, auto_backup_keep_count, updated_at)
        VALUES (1, ?, ?, ?, ?)
        """,
        (settings.raw_retention_days, settings.price_retention_days, settings.backup_keep_count, NOW_ISO),
    )

    conn.execute(
        """
        INSERT OR IGNORE INTO onboarding_state
        (id, client_key, status, current_step, answers_json, derived_summary_json, version, updated_at)
        VALUES (1, 'local-primary', 'not_started', 1, '{}', '{}', 1, ?)
        """,
        (NOW_ISO,),
    )

    conn.execute(
        """
        INSERT OR IGNORE INTO nutrition_preferences
        (id, goal, activity_level, meals_per_day, meal_distribution_json,
         default_tier, default_optimize_for, dietary_exclusions_json, excluded_ingredient_ids_json, updated_at)
        VALUES (1, 'recomposition', 'moderate', 4,
                '{"breakfast":0.25,"lunch":0.30,"dinner":0.28,"snack":0.17}',
                'cheap', 'balanced', '[]', '[]', ?)
        """,
        (NOW_ISO,),
    )

    conn.execute(
        """
        INSERT OR IGNORE INTO routine_preferences
        (id, wake_time, bedtime, office_weekdays_json, commute_one_way_min,
         training_days_per_week, preferred_training_window, equipment_access, updated_at)
        VALUES (1, '05:00', '21:00', '[1,3]', 120, 4, 'morning', 'full_gym', ?)
        """,
        (NOW_ISO,),
    )

    for dt in DAY_TEMPLATES:
        conn.execute(
            """
            INSERT OR REPLACE INTO day_templates
            (code, label, description, wake_time, sleep_time, is_office_day, blocks_json)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                dt["code"], dt["label"], dt["description"], dt["wake_time"],
                dt["sleep_time"], dt["is_office_day"], json.dumps(dt["blocks"], ensure_ascii=False),
            ),
        )

    for s in TRAINING_SESSIONS:
        conn.execute(
            """
            INSERT OR REPLACE INTO training_sessions
            (code, sort_order, name, duration_min, focus, rpe_target,
             requires_cardio_clearance, requires_cervical_clearance, is_optional, notes, items_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                s["code"], s["sort_order"], s["name"], s["duration_min"], s["focus"],
                s["rpe_target"], s["requires_cardio_clearance"], s["requires_cervical_clearance"],
                s["is_optional"], s["notes"], json.dumps(s["items"], ensure_ascii=False),
            ),
        )

    for ex in EXERCISES:
        slug, name, category, setup, execution, breathing, avoid, neck_safe, cardio_safe, ace_url, codes = ex
        conn.execute(
            """
            INSERT OR REPLACE INTO exercises
            (slug, name, category, setup, execution, breathing, avoid, neck_safe, cardio_safe, ace_url, session_codes_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (slug, name, category, setup, execution, breathing, avoid, neck_safe, cardio_safe, ace_url, json.dumps(codes)),
        )

    for item in INGREDIENTS:
        (
            slug, name, name_es, category, tier, unit,
            kcal, prot, carb, fat, fib, serving, notes,
            price_mxn, source_name,
            basis, yield_factor, min_g, max_g, step_g, allowed_slots,
        ) = item
        slots_json = json.dumps(allowed_slots)
        conn.execute(
            """
            INSERT INTO ingredients
            (slug, name, name_es, category, price_tier, unit,
             kcal_per_100g, protein_per_100g, carbs_per_100g, fat_per_100g,
             fiber_per_100g, typical_serving_g, notes, active,
             measurement_basis, yield_factor, min_serving_g, max_serving_g, step_g, allowed_slots_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(slug) DO UPDATE SET
                measurement_basis = excluded.measurement_basis,
                yield_factor = excluded.yield_factor,
                min_serving_g = excluded.min_serving_g,
                max_serving_g = excluded.max_serving_g,
                step_g = excluded.step_g,
                allowed_slots_json = excluded.allowed_slots_json
            """,
            (
                slug, name, name_es, category, tier, unit,
                kcal, prot, carb, fat, fib, serving, notes,
                basis, yield_factor, min_g, max_g, step_g, slots_json,
            ),
        )
        ing_row = conn.execute("SELECT id FROM ingredients WHERE slug = ?", (slug,)).fetchone()
        if ing_row:
            has_price = conn.execute(
                "SELECT 1 FROM market_prices WHERE ingredient_id = ? LIMIT 1",
                (ing_row["id"],),
            ).fetchone()
            if not has_price:
                conn.execute(
                    """
                    INSERT INTO market_prices
                    (ingredient_id, price_mxn, unit_qty, source_name, location, observed_date, is_live_snapshot, created_at)
                    VALUES (?, ?, 1.0, ?, 'CDMX / Estado de México', ?, 0, ?)
                    """,
                    (ing_row["id"], price_mxn, source_name, SEED_PRICE_DATE, NOW_ISO),
                )

    for mt in MEAL_TEMPLATES:
        conn.execute(
            """
            INSERT OR REPLACE INTO meal_templates
            (slug, slot, name, prep_note, components_json)
            VALUES (?, ?, ?, ?, ?)
            """,
            (mt["slug"], mt["slot"], mt["name"], mt["prep_note"], json.dumps(mt["components"])),
        )

    for rec in RESEARCH_RECORDS:
        topic, num, title, ay, pmid, doi, url, ev_level, audit_status, audit_notes, rule_link, summary = rec
        conn.execute(
            """
            INSERT OR REPLACE INTO research_records
            (topic, record_num, title, authors_year, pmid, doi, url,
             evidence_level, audit_status, audit_notes, planner_rule_link, summary)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (topic, num, title, ay, pmid, doi, url, ev_level, audit_status, audit_notes, rule_link, summary),
        )

    conn.commit()
