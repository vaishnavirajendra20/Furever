"""A curated veterinary knowledge base, grounding `app.triage.assessment`'s explanations
in real facts instead of an LLM's unaided recall.

Every entry below is written in this project's own words, describing facts gathered from
public veterinary reference material (VCA Animal Hospitals, the Merck/MSD Veterinary
Manual, Cornell University College of Veterinary Medicine, the American College of
Veterinary Surgeons, AKC, and PetMD) - never copied prose. This is the same rule the
project already applies to breed-standard content (CLAUDE.md: "facts are not copyrightable;
prose is - store structured attributes in your own words").

Two things this module deliberately does NOT do, matching the rest of Part 9's safety
architecture:

* It never touches urgency or red-flag detection. `app.triage.red_flags` is unaffected by
  anything here - a condition being "commonly associated with an emergency symptom" is
  descriptive metadata, not a second path to a verdict.
* It is a *retrieval* source, not a diagnosis. `matching_conditions` returns candidates by
  symptom overlap; `app.triage.assessment` still frames every explanation as a possibility,
  never a finding, and the output filter still runs on whatever text reaches the user.
"""

from __future__ import annotations

from app.schemas.evidence import StrictModel
from app.schemas.triage import BodySystem


class Condition(StrictModel):
    id: str
    name: str
    body_system: BodySystem
    description: str
    associated_symptom_ids: tuple[str, ...]
    # URLs are provenance pointers, not copied source text. Existing entries predate this
    # field and remain valid; new or reviewed entries should record their references.
    source_urls: tuple[str, ...] = ()


CONDITIONS: tuple[Condition, ...] = (
    # -- gastrointestinal ------------------------------------------------------------------
    Condition(
        id="gastroenteritis",
        name="Gastroenteritis",
        body_system=BodySystem.GASTROINTESTINAL,
        description=(
            "Inflammation of the stomach and intestines, often from diet, stress, or a mild "
            "infection. The most common cause of short-term vomiting, diarrhea, and reduced "
            "appetite in dogs."
        ),
        associated_symptom_ids=("vomiting_occasional", "vomiting_repeated", "diarrhea", "decreased_appetite"),
    ),
    Condition(
        id="dietary_indiscretion",
        name="Dietary indiscretion",
        body_system=BodySystem.GASTROINTESTINAL,
        description=(
            "Eating something unusual - spoiled food, trash, a sudden diet change, or fatty "
            "table scraps. A very common and usually self-limiting cause of vomiting or "
            "diarrhea."
        ),
        associated_symptom_ids=("vomiting_occasional", "diarrhea"),
    ),
    Condition(
        id="intestinal_parasites",
        name="Intestinal parasites",
        body_system=BodySystem.GASTROINTESTINAL,
        description=(
            "Roundworms, hookworms, whipworms, or Giardia living in the intestine. Common in "
            "puppies and can cause ongoing diarrhea, vomiting, poor appetite, and low energy "
            "even without severe illness."
        ),
        associated_symptom_ids=("diarrhea", "vomiting_occasional", "decreased_appetite", "lethargy_mild"),
    ),
    Condition(
        id="food_allergy_or_intolerance",
        name="Food allergy or intolerance",
        body_system=BodySystem.GASTROINTESTINAL,
        description=(
            "An adverse reaction to an ingredient in the diet. Can show up as digestive "
            "upset, itchy skin, or both, and typically needs a supervised diet trial to "
            "identify."
        ),
        associated_symptom_ids=("diarrhea", "vomiting_occasional", "itching_scratching"),
    ),
    Condition(
        id="pancreatitis",
        name="Pancreatitis",
        body_system=BodySystem.GASTROINTESTINAL,
        description=(
            "Inflammation of the pancreas, often triggered by a fatty meal. Common signs are "
            "vomiting, poor appetite, low energy, and abdominal discomfort; severity ranges "
            "from mild to serious."
        ),
        associated_symptom_ids=("vomiting_repeated", "vomiting_occasional", "decreased_appetite", "lethargy_mild"),
    ),
    Condition(
        id="intestinal_foreign_body",
        name="Swallowed object partially blocking the intestine",
        body_system=BodySystem.GASTROINTESTINAL,
        description=(
            "A toy, bone fragment, or other object lodged in the stomach or intestine. Often "
            "causes repeated vomiting and a dog that stops eating - worth mentioning "
            "explicitly to a vet if it's possible the dog swallowed something."
        ),
        associated_symptom_ids=("vomiting_repeated", "decreased_appetite", "lethargy_mild"),
    ),
    # -- dermatological ----------------------------------------------------------------------
    Condition(
        id="flea_allergy_dermatitis",
        name="Flea allergy dermatitis",
        body_system=BodySystem.DERMATOLOGICAL,
        description=(
            "An allergic reaction to flea saliva - a single bite can cause intense itching "
            "in a sensitive dog, even without an obvious flea infestation."
        ),
        associated_symptom_ids=("itching_scratching",),
    ),
    Condition(
        id="atopic_or_environmental_allergy",
        name="Atopic or environmental allergy",
        body_system=BodySystem.DERMATOLOGICAL,
        description=(
            "An allergic reaction to pollen, mold, dust, or similar environmental allergens. "
            "The most common overall cause of chronic itching in dogs today."
        ),
        associated_symptom_ids=("itching_scratching",),
    ),
    Condition(
        id="skin_infection",
        name="Bacterial or fungal skin infection",
        body_system=BodySystem.DERMATOLOGICAL,
        description=(
            "An overgrowth of bacteria or yeast on the skin, often secondary to allergies or "
            "moisture. Usually comes with itching plus hair loss, odor, redness, or scaling."
        ),
        associated_symptom_ids=("itching_scratching", "skin_lump"),
    ),
    Condition(
        id="lipoma",
        name="Lipoma (fatty lump)",
        body_system=BodySystem.DERMATOLOGICAL,
        description=(
            "A soft, movable, benign fatty growth under the skin - the most common type of "
            "lump found on dogs, especially older or overweight ones."
        ),
        associated_symptom_ids=("skin_lump",),
    ),
    Condition(
        id="cyst_or_abscess",
        name="Cyst or abscess",
        body_system=BodySystem.DERMATOLOGICAL,
        description=(
            "A sebaceous cyst (a blocked oil gland) or an abscess (a pocket of infection, "
            "often from a bite or puncture wound). Abscesses are typically painful, warm, "
            "and swollen."
        ),
        associated_symptom_ids=("skin_lump",),
    ),
    Condition(
        id="skin_tumor_needs_evaluation",
        name="A lump that needs veterinary evaluation to rule out a tumor",
        body_system=BodySystem.DERMATOLOGICAL,
        description=(
            "Fewer than half of new lumps on dogs turn out to be cancerous, but benign and "
            "malignant lumps can look identical from the outside - only a vet exam, and "
            "often a small sample, can tell them apart."
        ),
        associated_symptom_ids=("skin_lump",),
    ),
    # -- musculoskeletal ----------------------------------------------------------------------
    Condition(
        id="soft_tissue_strain",
        name="Muscle or ligament strain",
        body_system=BodySystem.MUSCULOSKELETAL,
        description=(
            "A pulled muscle or strained ligament from normal activity or a misstep - the "
            "most common cause of sudden limping that isn't from an obvious injury."
        ),
        associated_symptom_ids=("limping",),
    ),
    Condition(
        id="osteoarthritis",
        name="Osteoarthritis",
        body_system=BodySystem.MUSCULOSKELETAL,
        description=(
            "Chronic joint wear and inflammation, most common in older or larger dogs. "
            "Typically causes stiffness that's worse after rest and improves once the dog "
            "warms up moving around."
        ),
        associated_symptom_ids=("limping",),
    ),
    Condition(
        id="hip_or_elbow_dysplasia",
        name="Hip or elbow dysplasia",
        body_system=BodySystem.MUSCULOSKELETAL,
        description=(
            "A developmental joint abnormality, more common in certain larger breeds, that "
            "leads to chronic discomfort and lameness over time."
        ),
        associated_symptom_ids=("limping",),
    ),
    Condition(
        id="paw_or_nail_injury",
        name="Paw pad or nail injury",
        body_system=BodySystem.MUSCULOSKELETAL,
        description=(
            "A broken nail, cut paw pad, or embedded object in the foot - a common and "
            "usually straightforward cause of sudden limping worth checking for directly."
        ),
        associated_symptom_ids=("limping",),
    ),
    # -- respiratory / cardiovascular ---------------------------------------------------------
    Condition(
        id="kennel_cough",
        name="Kennel cough (infectious tracheobronchitis)",
        body_system=BodySystem.RESPIRATORY,
        description=(
            "A common, contagious airway infection causing a persistent, dry, honking "
            "cough. Usually mild and self-limiting in otherwise healthy adult dogs."
        ),
        associated_symptom_ids=("coughing_mild",),
    ),
    Condition(
        id="tracheal_collapse",
        name="Tracheal collapse",
        body_system=BodySystem.RESPIRATORY,
        description=(
            "A weakening of the windpipe's cartilage, most common in small and toy breeds, "
            "producing a dry, honking cough often worse with excitement or pulling on a "
            "collar."
        ),
        associated_symptom_ids=("coughing_mild",),
    ),
    Condition(
        id="early_heart_disease",
        name="Early heart disease",
        body_system=BodySystem.CARDIOVASCULAR,
        description=(
            "Heart conditions can cause a soft, persistent cough, often worse at night or "
            "when resting, well before other signs appear - worth mentioning to a vet "
            "especially in older or small-breed dogs."
        ),
        associated_symptom_ids=("coughing_mild",),
    ),
    Condition(
        id="airway_or_lung_disease",
        name="Airway or lung disease",
        body_system=BodySystem.RESPIRATORY,
        description=(
            "Pneumonia, a collapsed airway, heart failure with fluid in the lungs, or a "
            "brachycephalic (flat-faced) breed's airway anatomy can all cause laboured "
            "breathing - a sign that always warrants same-day veterinary attention."
        ),
        associated_symptom_ids=("respiratory_distress",),
    ),
    # -- general / metabolic ------------------------------------------------------------------
    Condition(
        id="diabetes_mellitus",
        name="Diabetes mellitus",
        body_system=BodySystem.GENERAL,
        description=(
            "A condition where the body can't regulate blood sugar properly, causing excess "
            "sugar - and water - to be lost in the urine. A classic early sign is drinking "
            "and urinating noticeably more than usual."
        ),
        associated_symptom_ids=("excessive_thirst", "decreased_appetite", "lethargy_mild"),
    ),
    Condition(
        id="kidney_disease",
        name="Kidney disease",
        body_system=BodySystem.UROGENITAL,
        description=(
            "Reduced kidney function means urine can't be concentrated properly, so the dog "
            "drinks more to keep up - often alongside reduced appetite and low energy, "
            "especially in older dogs."
        ),
        associated_symptom_ids=("excessive_thirst", "decreased_appetite", "lethargy_mild"),
    ),
    Condition(
        id="cushings_syndrome",
        name="Cushing's syndrome",
        body_system=BodySystem.GENERAL,
        description=(
            "A hormonal condition from excess cortisol, more common in older dogs, whose "
            "most recognizable early sign is a marked increase in thirst and urination."
        ),
        associated_symptom_ids=("excessive_thirst",),
    ),
    Condition(
        id="dental_disease",
        name="Dental or periodontal disease",
        body_system=BodySystem.GENERAL,
        description=(
            "Plaque and tartar buildup leading to gum inflammation - the single most common "
            "cause of bad breath in dogs, affecting most dogs to some degree by age three."
        ),
        associated_symptom_ids=("bad_breath",),
    ),
    Condition(
        id="early_infection_or_illness",
        name="An early, not-yet-specific infection or illness",
        body_system=BodySystem.GENERAL,
        description=(
            "Low energy and reduced appetite together are often simply the first sign the "
            "body gives of something else developing - useful to track alongside anything "
            "more specific that shows up over the next day or two."
        ),
        associated_symptom_ids=("lethargy_mild", "decreased_appetite"),
    ),
    Condition(
        id="heatstroke",
        name="Heatstroke",
        body_system=BodySystem.GENERAL,
        description=(
            "Dangerous overheating, most often from exercise in heat/humidity or being left "
            "somewhere hot. Can progress from heavy panting to collapse and organ damage "
            "within an hour without prompt cooling and veterinary care."
        ),
        associated_symptom_ids=("suspected_heatstroke",),
    ),
    # -- neurological ---------------------------------------------------------------------------
    Condition(
        id="idiopathic_epilepsy",
        name="Idiopathic epilepsy",
        body_system=BodySystem.NEUROLOGICAL,
        description=(
            "A seizure disorder with no identifiable underlying cause, typically starting "
            "between six months and six years of age. The most common reason a young or "
            "middle-aged dog develops recurring seizures."
        ),
        associated_symptom_ids=("seizure",),
    ),
    Condition(
        id="toxin_induced_seizure",
        name="Toxin exposure",
        body_system=BodySystem.NEUROLOGICAL,
        description=(
            "Certain human medications, chocolate, xylitol, and some plants or chemicals can "
            "trigger seizures - worth considering strongly if there's any chance of access "
            "to something toxic."
        ),
        associated_symptom_ids=("seizure", "suspected_toxin_ingestion"),
    ),
    Condition(
        id="structural_brain_disease",
        name="A structural brain problem (injury, tumor, or inflammation)",
        body_system=BodySystem.NEUROLOGICAL,
        description=(
            "Past head trauma, a brain tumor, or an infectious/inflammatory brain condition "
            "can all cause seizures or other sudden neurological signs, more often "
            "considered in older dogs or when signs are severe or worsening."
        ),
        associated_symptom_ids=("seizure", "sudden_neurological_signs"),
    ),
    Condition(
        id="hypoglycemia",
        name="Low blood sugar (hypoglycemia)",
        body_system=BodySystem.NEUROLOGICAL,
        description=(
            "Dangerously low blood sugar can cause weakness, seizures, or collapse - a "
            "particular risk in toy-breed puppies and small dogs that have gone a long "
            "stretch without eating."
        ),
        associated_symptom_ids=("seizure", "collapse"),
    ),
    Condition(
        id="vestibular_disease",
        name="Vestibular disease",
        body_system=BodySystem.NEUROLOGICAL,
        description=(
            "A balance-system problem causing sudden stumbling, a head tilt, and "
            "disorientation - often looks alarming but, especially in older dogs, is "
            "frequently a self-limiting condition of unknown cause rather than a stroke."
        ),
        associated_symptom_ids=("sudden_neurological_signs",),
    ),
    Condition(
        id="stroke",
        name="Stroke",
        body_system=BodySystem.NEUROLOGICAL,
        description=(
            "A sudden loss of blood flow in the brain. Can look nearly identical to "
            "vestibular disease at first, which is exactly why sudden loss of balance or "
            "disorientation always deserves a prompt veterinary exam rather than a "
            "wait-and-see approach."
        ),
        associated_symptom_ids=("sudden_neurological_signs",),
    ),
    # -- cardiovascular / bleeding ----------------------------------------------------------------
    Condition(
        id="heart_disease_or_arrhythmia",
        name="Heart disease or an abnormal heart rhythm",
        body_system=BodySystem.CARDIOVASCULAR,
        description=(
            "A common cause of fainting-like collapse (syncope): the heart briefly fails to "
            "pump enough blood to the brain, often during excitement or exertion, and the "
            "dog recovers within moments."
        ),
        associated_symptom_ids=("collapse",),
    ),
    Condition(
        id="internal_bleeding",
        name="Internal bleeding",
        body_system=BodySystem.CARDIOVASCULAR,
        description=(
            "Bleeding inside the abdomen or chest - from trauma, a ruptured mass such as a "
            "splenic tumor, or a clotting problem - can cause collapse and pale gums with "
            "no external wound visible at all."
        ),
        associated_symptom_ids=("collapse", "pale_or_blue_gums", "uncontrolled_bleeding"),
    ),
    Condition(
        id="anemia",
        name="Anemia",
        body_system=BodySystem.CARDIOVASCULAR,
        description=(
            "Too few red blood cells to carry adequate oxygen, from blood loss, cell "
            "destruction, or reduced production. Pale or white gums are one of the most "
            "recognizable signs."
        ),
        associated_symptom_ids=("pale_or_blue_gums",),
    ),
    Condition(
        id="shock",
        name="Shock",
        body_system=BodySystem.CARDIOVASCULAR,
        description=(
            "A dangerous drop in blood flow to the body's organs, which can follow severe "
            "infection, major dehydration, a severe allergic reaction, or significant blood "
            "loss - pale gums and collapse are hallmark signs."
        ),
        associated_symptom_ids=("pale_or_blue_gums", "collapse"),
    ),
    Condition(
        id="clotting_disorder",
        name="A blood clotting disorder",
        body_system=BodySystem.CARDIOVASCULAR,
        description=(
            "Inherited conditions like von Willebrand disease, or acquired ones like "
            "rodenticide (rat poison) exposure, prevent normal clot formation and can cause "
            "bleeding that won't stop on its own."
        ),
        associated_symptom_ids=("uncontrolled_bleeding",),
    ),
    # -- toxins --------------------------------------------------------------------------------
    Condition(
        id="chocolate_toxicity",
        name="Chocolate (theobromine) toxicity",
        body_system=BodySystem.GASTROINTESTINAL,
        description=(
            "Dogs metabolize theobromine in chocolate far slower than people do. Darker, "
            "more concentrated chocolate is more dangerous; signs range from vomiting to a "
            "racing heart rate and seizures."
        ),
        associated_symptom_ids=("suspected_toxin_ingestion",),
    ),
    Condition(
        id="xylitol_toxicity",
        name="Xylitol toxicity",
        body_system=BodySystem.GASTROINTESTINAL,
        description=(
            "Xylitol - found in sugar-free gum, some peanut butters, and baked goods - "
            "causes a rapid, dangerous blood sugar crash and can lead to liver failure, "
            "often within 30 minutes of eating it."
        ),
        associated_symptom_ids=("suspected_toxin_ingestion", "collapse"),
    ),
    Condition(
        id="grape_raisin_toxicity",
        name="Grape or raisin toxicity",
        body_system=BodySystem.UROGENITAL,
        description=(
            "Grapes and raisins can cause sudden kidney failure in some dogs - some dogs "
            "seem far more sensitive than others, and even small amounts are treated as a "
            "genuine risk."
        ),
        associated_symptom_ids=("suspected_toxin_ingestion",),
    ),
    Condition(
        id="rodenticide_toxicity",
        name="Rodenticide (rat/mouse poison) toxicity",
        body_system=BodySystem.CARDIOVASCULAR,
        description=(
            "Many rodenticides block the body's ability to use vitamin K, needed for normal "
            "blood clotting - bleeding can appear delayed, sometimes days after exposure."
        ),
        associated_symptom_ids=("suspected_toxin_ingestion", "uncontrolled_bleeding"),
    ),
    # -- trauma / urogenital / reproductive -------------------------------------------------------
    Condition(
        id="blunt_trauma_internal_injury",
        name="Internal injury from blunt trauma",
        body_system=BodySystem.TRAUMA,
        description=(
            "Being hit by a vehicle or falling from height can bruise or tear internal "
            "organs with no visible external wound - dogs often mask pain afterward, so "
            "injuries can take hours to become obvious."
        ),
        associated_symptom_ids=("major_trauma",),
    ),
    Condition(
        id="urinary_obstruction",
        name="Urinary tract obstruction",
        body_system=BodySystem.UROGENITAL,
        description=(
            "Bladder stones, urethral stones, or (in males) prostate disease can physically "
            "block urine flow. Male dogs are affected more often because of their longer, "
            "narrower urethra; a full blockage is life-threatening within days."
        ),
        associated_symptom_ids=("unable_to_urinate",),
    ),
    Condition(
        id="dystocia_uterine_inertia",
        name="Dystocia (difficult birth)",
        body_system=BodySystem.REPRODUCTIVE,
        description=(
            "Difficulty delivering puppies, most often from weak/absent contractions, a "
            "puppy too large to pass, or malpositioning. More common in toy and "
            "flat-faced breeds and in very small litters."
        ),
        associated_symptom_ids=("difficulty_giving_birth",),
    ),
    # -- bloat ---------------------------------------------------------------------------------
    Condition(
        id="gastric_dilatation_volvulus",
        name="Gastric dilatation-volvulus (bloat)",
        body_system=BodySystem.GASTROINTESTINAL,
        description=(
            "The stomach fills with gas and twists on itself, cutting off blood flow. Most "
            "common in large, deep-chested breeds and can go from first signs to "
            "life-threatening within one to two hours."
        ),
        associated_symptom_ids=("distended_abdomen", "unproductive_retching"),
    ),
    # -- expanded 2026-09-10, at the project owner's request for broader coverage ---------------
    Condition(
        id="pyometra",
        name="Pyometra",
        body_system=BodySystem.REPRODUCTIVE,
        description=(
            "A serious uterine infection in unspayed female dogs, usually developing four "
            "to eight weeks after a heat cycle. Often causes lethargy, reduced appetite, "
            "increased thirst, and a swollen abdomen, and can progress to a life-threatening "
            "emergency if untreated."
        ),
        associated_symptom_ids=("lethargy_mild", "decreased_appetite", "excessive_thirst", "distended_abdomen"),
    ),
    Condition(
        id="addisons_disease",
        name="Addison's disease (hypoadrenocorticism)",
        body_system=BodySystem.GENERAL,
        description=(
            "A hormonal condition where the adrenal glands don't produce enough of the "
            "hormones the body needs. Signs are often vague - poor appetite and low energy "
            "- but a sudden severe episode ('Addisonian crisis') can cause collapse and is "
            "a true emergency."
        ),
        associated_symptom_ids=("lethargy_mild", "decreased_appetite", "collapse"),
    ),
    Condition(
        id="hypothyroidism",
        name="Hypothyroidism",
        body_system=BodySystem.GENERAL,
        description=(
            "An underactive thyroid gland slows the body's metabolism, commonly causing "
            "low energy, weight gain without eating more, and coat or skin changes. "
            "Diagnosed with a blood test and managed with lifelong daily medication."
        ),
        associated_symptom_ids=("lethargy_mild",),
    ),
    Condition(
        id="cranial_cruciate_ligament_injury",
        name="Cranial cruciate ligament injury",
        body_system=BodySystem.MUSCULOSKELETAL,
        description=(
            "A weakened or torn knee ligament - one of the most common causes of hind-leg "
            "lameness in dogs. A partial tear can worsen gradually; a sudden refusal to bear "
            "weight on a hind leg often means a full rupture."
        ),
        associated_symptom_ids=("limping",),
    ),
    Condition(
        id="intervertebral_disc_disease",
        name="Intervertebral disc disease (a slipped or bulging disc)",
        body_system=BodySystem.MUSCULOSKELETAL,
        description=(
            "A spinal disc pressing on the spinal cord, common in long-backed breeds like "
            "Dachshunds. Can cause back pain and limb lameness alone, or - in more severe "
            "cases - weakness, wobbliness, or paralysis in the hind legs."
        ),
        associated_symptom_ids=("limping", "sudden_neurological_signs"),
    ),
    Condition(
        id="ear_infection",
        name="Ear infection (otitis externa)",
        body_system=BodySystem.DERMATOLOGICAL,
        description=(
            "Inflammation or infection of the ear canal, from allergies, moisture, "
            "parasites, or bacteria/yeast. One of the most common reasons dogs are brought "
            "to the vet, typically causing head shaking, ear scratching, and odor."
        ),
        associated_symptom_ids=("itching_scratching",),
    ),
    Condition(
        id="sarcoptic_mange",
        name="Sarcoptic mange (scabies)",
        body_system=BodySystem.DERMATOLOGICAL,
        description=(
            "A contagious mite infestation causing intense itching, often starting on the "
            "ears, elbows, and belly. Considerably itchier than most allergies and can "
            "spread to other pets or people in the household."
        ),
        associated_symptom_ids=("itching_scratching",),
    ),
    Condition(
        id="ringworm",
        name="Ringworm (a fungal skin infection)",
        body_system=BodySystem.DERMATOLOGICAL,
        description=(
            "Despite the name, a fungus, not a worm - causes circular patches of hair loss "
            "and scaly or red skin, most often on the face, ears, or feet. Contagious "
            "between pets and people, and spores can persist in the home for a long time."
        ),
        associated_symptom_ids=("skin_lump", "itching_scratching"),
    ),
    Condition(
        id="onion_garlic_toxicity",
        name="Onion or garlic toxicity",
        body_system=BodySystem.CARDIOVASCULAR,
        description=(
            "Onions, garlic, and related plants damage red blood cells and can cause anemia "
            "- signs like weakness and pale or bluish gums often don't appear until several "
            "days after eating them, which makes remembering the exposure worth mentioning "
            "even if it seems like old news."
        ),
        associated_symptom_ids=("suspected_toxin_ingestion", "pale_or_blue_gums"),
    ),
    Condition(
        id="eclampsia",
        name="Eclampsia (a nursing mother's low blood calcium)",
        body_system=BodySystem.REPRODUCTIVE,
        description=(
            "A dangerous drop in blood calcium in a nursing mother, usually when puppies "
            "are one to five weeks old and milk production is highest. Progresses from "
            "restlessness and muscle tremors to seizures or collapse if not treated quickly."
        ),
        associated_symptom_ids=("seizure", "collapse"),
    ),
    Condition(
        id="lyme_disease",
        name="Lyme disease",
        body_system=BodySystem.MUSCULOSKELETAL,
        description=(
            "A tick-borne bacterial infection. A hallmark sign is lameness that shifts from "
            "one leg to another over time, often with fever, swollen joints, and low "
            "energy, typically weeks to months after the tick bite."
        ),
        associated_symptom_ids=("limping", "lethargy_mild"),
    ),
    Condition(
        id="heartworm_disease",
        name="Heartworm disease",
        body_system=BodySystem.CARDIOVASCULAR,
        description=(
            "Parasitic worms living in the heart and lung blood vessels, spread by "
            "mosquitoes. Early disease often causes only a mild, persistent cough after "
            "exercise; advanced disease can progress to heart failure."
        ),
        associated_symptom_ids=("coughing_mild", "lethargy_mild"),
    ),
    Condition(
        id="laryngeal_paralysis",
        name="Laryngeal paralysis",
        body_system=BodySystem.RESPIRATORY,
        description=(
            "The voice box's cartilages stop opening and closing normally, most often in "
            "older large-breed dogs. Starts as a dry cough and raspy breathing that slowly "
            "worsens over months, eventually to real difficulty breathing during exertion "
            "or heat."
        ),
        associated_symptom_ids=("coughing_mild", "respiratory_distress"),
    ),
    Condition(
        id="lymphoma_or_other_cancer",
        name="Lymphoma or another cancer",
        body_system=BodySystem.GENERAL,
        description=(
            "Often first noticed as painless, firm, movable swelling of the lymph nodes "
            "(under the jaw, in front of the shoulders, or behind the knees), sometimes "
            "alongside low energy, reduced appetite, or weight loss."
        ),
        associated_symptom_ids=("skin_lump", "lethargy_mild", "decreased_appetite"),
    ),
    Condition(
        id="ibuprofen_or_nsaid_toxicity",
        name="Ibuprofen or other human NSAID toxicity",
        body_system=BodySystem.GASTROINTESTINAL,
        description=(
            "Human anti-inflammatory painkillers are far more toxic to dogs than to people "
            "at the same relative dose - even a modest amount can cause stomach ulcers, "
            "vomiting, and kidney damage, with small dogs at the greatest risk."
        ),
        associated_symptom_ids=("suspected_toxin_ingestion", "vomiting_occasional"),
    ),
    Condition(
        id="marijuana_thc_toxicity",
        name="Marijuana (THC) toxicity",
        body_system=BodySystem.NEUROLOGICAL,
        description=(
            "Ingesting cannabis - including edibles - commonly causes wobbly, uncoordinated "
            "movement, disorientation, and low energy within a few hours. Usually not "
            "life-threatening, but effects can last more than a day."
        ),
        associated_symptom_ids=("suspected_toxin_ingestion", "sudden_neurological_signs"),
    ),
    # -- infectious / zoonotic disease, added 2026-09-10 at the project owner's request -----
    # after noticing rabies never surfaced. It couldn't have: nothing in the ontology named a
    # bite exposure, a behavior change, or hypersalivation, so no query could ever match it -
    # not a knowledge-base gap alone, an ontology gap. See app.triage.ontology for the four
    # new symptoms these conditions attach to, and PROJECT_STATE.md section 3.7 for the
    # judgement call on why the bite-exposure symptom is high-severity rather than a new red
    # flag.
    Condition(
        id="rabies",
        name="Rabies",
        body_system=BodySystem.NEUROLOGICAL,
        description=(
            "A fatal viral infection of the nervous system, spread through the bite or "
            "saliva of an infected animal - most often a bat, raccoon, skunk, or fox, or an "
            "unvaccinated dog or cat. Early signs are often a sudden change in behavior "
            "(unusual aggression, fearfulness, or unusual friendliness) and excessive "
            "drooling from difficulty swallowing, progressing to weakness, paralysis, and "
            "seizures. Any bite or scratch from a wild or unknown-vaccination animal needs "
            "prompt veterinary and public-health follow-up whether or not symptoms have "
            "started yet - rabies is essentially always fatal once symptoms appear, which is "
            "exactly why the exposure itself, not just symptoms, is treated as urgent."
        ),
        associated_symptom_ids=(
            "possible_bite_or_scratch_from_unknown_animal",
            "unusual_behavior_or_aggression",
            "hypersalivation_or_difficulty_swallowing",
            "sudden_neurological_signs",
            "seizure",
        ),
    ),
    Condition(
        id="canine_parvovirus",
        name="Canine parvovirus",
        body_system=BodySystem.GASTROINTESTINAL,
        description=(
            "A highly contagious virus that attacks the intestinal lining, most dangerous in "
            "puppies and unvaccinated dogs. The classic picture is severe, repeated vomiting "
            "together with bloody diarrhea, loss of appetite, and rapidly draining energy - "
            "dogs can deteriorate within a day, so it needs prompt in-clinic testing and "
            "treatment rather than a wait-and-see approach, especially in a puppy."
        ),
        associated_symptom_ids=(
            "vomiting_repeated",
            "bloody_stool_or_vomit",
            "diarrhea",
            "decreased_appetite",
            "lethargy_mild",
        ),
    ),
    Condition(
        id="canine_distemper",
        name="Canine distemper",
        body_system=BodySystem.RESPIRATORY,
        description=(
            "A contagious viral disease, mainly in puppies and unvaccinated dogs, that can "
            "affect the respiratory, digestive, and nervous systems together - typically "
            "starting with a cough, discharge from the eyes or nose, vomiting, or diarrhea, "
            "and in more advanced cases progressing to seizures or other neurological signs. "
            "There's no cure, only supportive care, which is why prompt evaluation of any "
            "unvaccinated puppy showing these signs matters."
        ),
        associated_symptom_ids=(
            "coughing_mild",
            "vomiting_occasional",
            "diarrhea",
            "decreased_appetite",
            "lethargy_mild",
            "sudden_neurological_signs",
        ),
    ),
    Condition(
        id="leptospirosis",
        name="Leptospirosis",
        body_system=BodySystem.UROGENITAL,
        description=(
            "A bacterial infection usually picked up from contaminated water, soil, or "
            "wildlife urine, that mainly damages the kidneys and liver. Common early signs "
            "are increased thirst and urination, low energy, reduced appetite, and vomiting. "
            "It's zoonotic - people in the household can catch it too - so a suspected case "
            "needs both prompt veterinary care and sensible hygiene precautions around the "
            "dog's urine."
        ),
        associated_symptom_ids=(
            "excessive_thirst",
            "decreased_appetite",
            "lethargy_mild",
            "vomiting_occasional",
        ),
    ),
    Condition(
        id="acute_hemorrhagic_diarrhea_syndrome",
        name="Acute hemorrhagic diarrhea syndrome",
        body_system=BodySystem.GASTROINTESTINAL,
        description=(
            "A sudden, severe onset of bloody, often jelly-like diarrhea in an otherwise "
            "healthy adult dog, sometimes with vomiting - the underlying cause isn't fully "
            "understood, but it can cause dangerous fluid loss quickly despite looking, at "
            "first, like ordinary indigestion. Its symptoms overlap heavily with parvovirus, "
            "which is exactly why a vet visit - and often a parvo test - is the only "
            "reliable way to tell them apart rather than guessing at home."
        ),
        associated_symptom_ids=(
            "bloody_stool_or_vomit",
            "vomiting_repeated",
            "lethargy_mild",
            "decreased_appetite",
        ),
    ),
    # -- expanded 2026-09-16, at the project owner's request for broader illness coverage.
    # Eye disease in particular was a genuine gap - nothing in the ontology or this
    # knowledge base named an eye symptom at all before this pass, so no eye condition
    # could ever have surfaced no matter what was reported (the same category of gap the
    # 2026-09-10 rabies pass fixed for bite exposure). Deliberately does NOT add canine
    # cognitive dysfunction - that was already considered and rejected on 2026-09-10
    # because forcing it onto an ontology symptom framed around noticeable/sudden change
    # would have been misleading for CCD's typically gradual, senior-onset presentation;
    # nothing about that reasoning has changed, so it stays out here too rather than being
    # silently reconsidered.
    Condition(
        id="conjunctivitis",
        name="Conjunctivitis",
        body_system=BodySystem.GENERAL,
        description=(
            "Inflammation of the pink tissue around the eye, from allergies, irritants, or "
            "infection. The most common cause of red, watery, or goopy eyes, usually not "
            "especially painful on its own."
        ),
        associated_symptom_ids=("eye_discharge_redness_or_squinting",),
    ),
    Condition(
        id="corneal_ulcer_or_scratch",
        name="Corneal ulcer or scratch",
        body_system=BodySystem.GENERAL,
        description=(
            "A scratch or sore on the clear surface of the eye, often from a scuffle, a "
            "scratch from grass or a branch, or something as simple as rough play. Usually "
            "more painful than conjunctivitis - a dog holding the eye shut or pawing at it "
            "is a meaningful sign worth mentioning to a vet promptly, since an untreated "
            "ulcer can worsen quickly."
        ),
        associated_symptom_ids=("eye_discharge_redness_or_squinting",),
    ),
    Condition(
        id="dry_eye_keratoconjunctivitis_sicca",
        name="Dry eye (keratoconjunctivitis sicca)",
        body_system=BodySystem.GENERAL,
        description=(
            "Reduced tear production leaves the eye surface dry and irritated, causing "
            "chronic thick discharge and redness. Common in certain breeds and usually "
            "needs ongoing management once diagnosed."
        ),
        associated_symptom_ids=("eye_discharge_redness_or_squinting",),
    ),
    Condition(
        id="cataracts",
        name="Cataracts",
        body_system=BodySystem.GENERAL,
        description=(
            "Clouding of the eye's lens, from aging, diabetes, or genetics. Usually "
            "develops gradually and doesn't cause pain or discharge on its own, though "
            "vision loss can become significant over time."
        ),
        associated_symptom_ids=("eye_discharge_redness_or_squinting",),
    ),
    Condition(
        id="glaucoma",
        name="Glaucoma",
        body_system=BodySystem.GENERAL,
        description=(
            "A dangerous rise in pressure inside the eye. Sudden onset with a red, cloudy, "
            "or visibly painful eye - especially with squinting or apparent vision loss - "
            "is a genuine ophthalmic urgency, since permanent vision loss can happen within "
            "hours without prompt treatment."
        ),
        associated_symptom_ids=("eye_discharge_redness_or_squinting",),
    ),
    Condition(
        id="brachycephalic_airway_syndrome",
        name="Brachycephalic airway syndrome",
        body_system=BodySystem.RESPIRATORY,
        description=(
            "The combination of narrow nostrils, an elongated soft palate, and a narrowed "
            "windpipe common in flat-faced breeds, which together make breathing "
            "noticeably noisier and less efficient - worse in heat, with exercise, or when "
            "excited, and worth discussing with a vet even before it becomes an emergency."
        ),
        associated_symptom_ids=("nasal_discharge_or_sneezing", "coughing_mild"),
    ),
    Condition(
        id="nasal_foreign_body_or_infection",
        name="Nasal foreign body or infection",
        body_system=BodySystem.RESPIRATORY,
        description=(
            "A grass awn or other object lodged in the nose, or a nasal infection, "
            "commonly causes sudden sneezing and one-sided discharge - often with a "
            "surprising amount of pawing at the nose."
        ),
        associated_symptom_ids=("nasal_discharge_or_sneezing",),
    ),
    Condition(
        id="canine_influenza",
        name="Canine influenza",
        body_system=BodySystem.RESPIRATORY,
        description=(
            "A contagious respiratory virus, spreading easily anywhere dogs mix closely "
            "(boarding, daycare, parks). Signs overlap heavily with kennel cough - "
            "coughing, nasal discharge, and sometimes fever - and most dogs recover with "
            "supportive care, though a minority develop more serious pneumonia."
        ),
        associated_symptom_ids=("nasal_discharge_or_sneezing", "coughing_mild", "lethargy_mild"),
    ),
    Condition(
        id="urinary_tract_infection",
        name="Urinary tract infection",
        body_system=BodySystem.UROGENITAL,
        description=(
            "A bacterial infection of the bladder or urethra - one of the most common "
            "reasons for straining, frequent urination, or blood-tinged urine, and "
            "generally much less immediately dangerous than a full obstruction, though "
            "still worth prompt veterinary attention."
        ),
        associated_symptom_ids=("increased_urination_frequency", "blood_in_urine"),
    ),
    Condition(
        id="bladder_stones_urolithiasis",
        name="Bladder stones (urolithiasis)",
        body_system=BodySystem.UROGENITAL,
        description=(
            "Mineral stones forming in the bladder, which can irritate the bladder lining "
            "(causing blood in the urine and frequent straining) and, in some dogs, "
            "progress to a full obstruction - the same emergency `unable_to_urinate` "
            "already screens for."
        ),
        associated_symptom_ids=("blood_in_urine", "increased_urination_frequency"),
    ),
    Condition(
        id="prostatic_disease",
        name="Prostate disease",
        body_system=BodySystem.UROGENITAL,
        description=(
            "In intact male dogs, an enlarged or infected prostate can cause straining to "
            "urinate or defecate, blood in the urine, or discharge - more common with "
            "increasing age in dogs that haven't been neutered."
        ),
        associated_symptom_ids=("blood_in_urine", "reproductive_discharge_or_swelling"),
    ),
    Condition(
        id="inflammatory_bowel_disease",
        name="Inflammatory bowel disease",
        body_system=BodySystem.GASTROINTESTINAL,
        description=(
            "Chronic inflammation of the intestinal lining causing ongoing or recurring "
            "vomiting, diarrhea, or weight loss despite normal eating - typically "
            "considered once short-term causes have been ruled out, since diagnosis "
            "usually needs more than a single episode to confirm."
        ),
        associated_symptom_ids=("diarrhea", "vomiting_occasional", "unexplained_weight_loss"),
    ),
    Condition(
        id="anal_gland_impaction_or_infection",
        name="Anal gland impaction or infection",
        body_system=BodySystem.GASTROINTESTINAL,
        description=(
            "The small scent glands beside the anus can become full, impacted, or "
            "infected, causing scooting, licking, or an unpleasant odor - one of the most "
            "common everyday reasons dogs are brought to the vet, and usually "
            "straightforward to resolve."
        ),
        associated_symptom_ids=("scooting_or_licking_rear_end",),
    ),
    Condition(
        id="megaesophagus_or_esophageal_disease",
        name="Megaesophagus or other esophageal disease",
        body_system=BodySystem.GASTROINTESTINAL,
        description=(
            "A weakened or enlarged esophagus fails to move food normally into the "
            "stomach, so food comes back up with little effort shortly after eating - "
            "distinct from vomiting, and worth describing precisely to a vet since the "
            "two are managed very differently."
        ),
        associated_symptom_ids=("regurgitation_or_difficulty_eating",),
    ),
    Condition(
        id="constipation_or_obstipation",
        name="Constipation",
        body_system=BodySystem.GASTROINTESTINAL,
        description=(
            "Difficulty or reduced frequency passing stool, from dehydration, low fiber, "
            "swallowed bone fragments, or a painful joint that makes the squatting posture "
            "uncomfortable. Usually manageable, but worth a vet check if it persists."
        ),
        associated_symptom_ids=("straining_or_infrequent_bowel_movements",),
    ),
    Condition(
        id="demodectic_mange",
        name="Demodectic mange",
        body_system=BodySystem.DERMATOLOGICAL,
        description=(
            "An overgrowth of mites that live in small numbers on every dog's skin "
            "normally, most common in young dogs or ones with an underlying immune "
            "issue. Usually causes patchy hair loss with surprisingly little itching - "
            "a useful clue that distinguishes it from most allergic skin disease."
        ),
        associated_symptom_ids=("hair_loss_or_flaky_skin",),
    ),
    Condition(
        id="hot_spot_acute_moist_dermatitis",
        name="Hot spot (acute moist dermatitis)",
        body_system=BodySystem.DERMATOLOGICAL,
        description=(
            "A red, moist, rapidly-spreading patch of irritated skin, usually starting "
            "from a dog licking or scratching one spot excessively - can go from a small "
            "patch to a large raw area within a day, so it's worth addressing promptly "
            "even though it isn't dangerous."
        ),
        associated_symptom_ids=("itching_scratching", "hair_loss_or_flaky_skin"),
    ),
    Condition(
        id="seborrhea",
        name="Seborrhea",
        body_system=BodySystem.DERMATOLOGICAL,
        description=(
            "A skin condition causing excess oil or flaking, either inherited or "
            "secondary to an underlying allergy, hormonal problem, or infection. Often "
            "comes with a distinct odor."
        ),
        associated_symptom_ids=("hair_loss_or_flaky_skin",),
    ),
    Condition(
        id="patellar_luxation",
        name="Patellar luxation",
        body_system=BodySystem.MUSCULOSKELETAL,
        description=(
            "The kneecap slips out of its normal groove, common in small-breed dogs. Signs "
            "range from an occasional skip or hop on one hind leg to a more constant "
            "lameness, depending on severity."
        ),
        associated_symptom_ids=("limping",),
    ),
    Condition(
        id="panosteitis",
        name="Panosteitis (\"growing pains\")",
        body_system=BodySystem.MUSCULOSKELETAL,
        description=(
            "A self-limiting bone inflammation in young, fast-growing large-breed dogs, "
            "causing lameness that can shift between legs over weeks to months. Usually "
            "resolves on its own by around age two."
        ),
        associated_symptom_ids=("limping", "stiffness_after_rest_or_reluctance_to_move"),
    ),
    Condition(
        id="immune_mediated_polyarthritis",
        name="Immune-mediated polyarthritis",
        body_system=BodySystem.MUSCULOSKELETAL,
        description=(
            "The immune system attacks multiple joints at once, causing swelling, "
            "stiffness, and often fever across more than one leg - distinguished from "
            "Lyme disease mainly by the absence of a tick-bite risk and by blood/joint "
            "testing, which is why a vet visit rather than a tick-borne-disease assumption "
            "is the right next step."
        ),
        associated_symptom_ids=("swollen_or_painful_joint", "stiffness_after_rest_or_reluctance_to_move", "lethargy_mild"),
    ),
    Condition(
        id="bone_fracture",
        name="A possible bone fracture",
        body_system=BodySystem.MUSCULOSKELETAL,
        description=(
            "A broken bone from trauma - a fall, being stepped on, or a vehicle impact. A "
            "leg held completely off the ground, visible swelling, or an obviously "
            "abnormal angle after an injury are all worth an urgent vet visit rather than "
            "waiting to see if it improves."
        ),
        associated_symptom_ids=("major_trauma", "swollen_or_painful_joint"),
    ),
    Condition(
        id="mitral_valve_disease",
        name="Mitral valve disease",
        body_system=BodySystem.CARDIOVASCULAR,
        description=(
            "Progressive degeneration of one of the heart's valves, especially common in "
            "small-breed dogs as they age. Often first noticed as a soft heart murmur at a "
            "routine exam, well before a cough or other signs appear."
        ),
        associated_symptom_ids=("coughing_mild", "lethargy_mild"),
    ),
    Condition(
        id="dilated_cardiomyopathy",
        name="Dilated cardiomyopathy",
        body_system=BodySystem.CARDIOVASCULAR,
        description=(
            "The heart muscle weakens and the heart chambers enlarge, reducing pumping "
            "efficiency - more common in certain large breeds, and in some cases linked to "
            "diet. Can progress silently before causing coughing, low energy, or collapse."
        ),
        associated_symptom_ids=("coughing_mild", "lethargy_mild", "collapse"),
    ),
    Condition(
        id="immune_mediated_hemolytic_anemia",
        name="Immune-mediated hemolytic anemia",
        body_system=BodySystem.CARDIOVASCULAR,
        description=(
            "The immune system destroys the dog's own red blood cells faster than they "
            "can be replaced - a serious cause of anemia that can develop over just a few "
            "days, sometimes with no obvious trigger. Pale gums with unusual tiredness is "
            "worth same-day veterinary attention rather than a wait-and-see approach."
        ),
        associated_symptom_ids=("pale_or_blue_gums", "lethargy_mild"),
    ),
    Condition(
        id="mammary_tumors",
        name="Mammary tumors",
        body_system=BodySystem.REPRODUCTIVE,
        description=(
            "Lumps in the mammary tissue, more common in unspayed females - roughly half "
            "turn out to be malignant, which is why any new mammary lump is worth a "
            "prompt vet exam rather than a wait-and-see approach, the same logic as any "
            "other new lump."
        ),
        associated_symptom_ids=("skin_lump", "reproductive_discharge_or_swelling"),
    ),
    Condition(
        id="pseudopregnancy",
        name="Pseudopregnancy (false pregnancy)",
        body_system=BodySystem.REPRODUCTIVE,
        description=(
            "A hormonal rebound after a heat cycle that mimics pregnancy in an unspayed "
            "female - can include mammary swelling, nesting behavior, and even mothering "
            "behavior toward toys, without an actual pregnancy. Usually resolves on its "
            "own within a few weeks."
        ),
        associated_symptom_ids=("reproductive_discharge_or_swelling", "unusual_behavior_or_aggression"),
    ),
    Condition(
        id="benign_prostatic_hyperplasia",
        name="Benign prostatic hyperplasia",
        body_system=BodySystem.REPRODUCTIVE,
        description=(
            "A non-cancerous enlargement of the prostate, very common in older intact male "
            "dogs. Usually causes only mild signs like slight discharge or straining, but "
            "worth mentioning at a vet visit since it's simple to confirm."
        ),
        associated_symptom_ids=("reproductive_discharge_or_swelling",),
    ),
    Condition(
        id="obesity_related_health_risk",
        name="Obesity-related health risk",
        body_system=BodySystem.GENERAL,
        description=(
            "Excess body weight on its own raises the risk of joint disease, diabetes, "
            "and heart/breathing strain - gradual weight gain without a diet change is "
            "worth a vet visit both to rule out a hormonal cause (like hypothyroidism or "
            "Cushing's) and to set a healthy target weight."
        ),
        associated_symptom_ids=("unexplained_weight_gain",),
    ),
    # -- source-reviewed coverage expansion -------------------------------------------------
    Condition(
        id="liver_disease",
        name="Liver disease",
        body_system=BodySystem.GASTROINTESTINAL,
        description=(
            "A broad group of disorders that can reduce liver function. Possible signs "
            "include poor appetite, vomiting or diarrhea, weight loss, increased thirst, "
            "abdominal fluid, bleeding problems, or neurologic changes; blood tests and "
            "imaging are needed to identify the cause."
        ),
        associated_symptom_ids=(
            "vomiting_occasional",
            "diarrhea",
            "decreased_appetite",
            "lethargy_mild",
            "excessive_thirst",
            "unexplained_weight_loss",
            "distended_abdomen",
            "seizure",
            "nosebleed_or_unusual_bleeding",
            "yellow_eyes_or_gums",
        ),
        source_urls=(
            "https://www.msdvetmanual.com/dog-owners/digestive-disorders-of-dogs/disorders-of-the-liver-and-gallbladder-in-dogs",
        ),
    ),
    Condition(
        id="ehrlichiosis",
        name="Ehrlichiosis",
        body_system=BodySystem.GENERAL,
        description=(
            "A tick-borne bacterial infection that may cause fever, low energy, poor "
            "appetite, swollen lymph nodes, lameness, bleeding tendencies, or neurologic "
            "signs. A blood test and sometimes PCR are needed because signs overlap with "
            "other tick-borne diseases."
        ),
        associated_symptom_ids=(
            "fever_or_shivering",
            "lethargy_mild",
            "decreased_appetite",
            "swollen_lymph_nodes",
            "limping",
            "nosebleed_or_unusual_bleeding",
            "sudden_neurological_signs",
        ),
        source_urls=(
            "https://www.msdvetmanual.com/infectious-diseases/rickettsial-diseases-in-dogs/ehrlichiosis-in-dogs",
        ),
    ),
    Condition(
        id="anaplasmosis",
        name="Anaplasmosis",
        body_system=BodySystem.GENERAL,
        description=(
            "A tick-borne infection that is often mild or silent but can cause fever, "
            "low energy, poor appetite, lameness, bleeding tendencies, or enlarged lymph "
            "nodes. A positive antibody test can indicate previous exposure, so a vet may "
            "use bloodwork or PCR to assess active disease."
        ),
        associated_symptom_ids=(
            "fever_or_shivering",
            "lethargy_mild",
            "decreased_appetite",
            "limping",
            "swollen_lymph_nodes",
            "nosebleed_or_unusual_bleeding",
            "vomiting_occasional",
            "diarrhea",
        ),
        source_urls=(
            "https://www.vet.cornell.edu/departments-centers-and-institutes/riney-canine-health-center/canine-health-topics/anaplasmosis",
            "https://www.msdvetmanual.com/infectious-diseases/rickettsial-diseases-in-dogs/anaplasmosis-in-dogs",
        ),
    ),
    Condition(
        id="infectious_canine_hepatitis",
        name="Infectious canine hepatitis",
        body_system=BodySystem.GENERAL,
        description=(
            "A contagious canine adenovirus infection that can range from mild fever and "
            "lethargy to liver injury, clotting problems, eye changes, and severe illness. "
            "Vaccination reduces risk, while PCR, antibody testing, or other veterinary "
            "testing may be needed for confirmation."
        ),
        associated_symptom_ids=(
            "fever_or_shivering",
            "lethargy_mild",
            "decreased_appetite",
            "vomiting_occasional",
            "diarrhea",
            "eye_discharge_redness_or_squinting",
            "nosebleed_or_unusual_bleeding",
            "yellow_eyes_or_gums",
        ),
        source_urls=(
            "https://www.msdvetmanual.com/infectious-diseases/infectious-canine-hepatitis/infectious-canine-hepatitis",
        ),
    ),
)

_BY_SYMPTOM: dict[str, list[Condition]] = {}
for _condition in CONDITIONS:
    for _symptom_id in _condition.associated_symptom_ids:
        _BY_SYMPTOM.setdefault(_symptom_id, []).append(_condition)


def matching_conditions(present_symptom_ids: set[str], *, limit: int = 5) -> list[Condition]:
    """Known conditions whose associated symptoms overlap with what's been reported.

    Ranked by a specificity-weighted score, not a raw overlap count. Each shared symptom
    contributes `1 / (how many known conditions reference that symptom)`, so a symptom
    named by almost everything in the knowledge base (vomiting, decreased appetite,
    lethargy...) counts for less per match than one only a couple of conditions share.
    Plain overlap counting meant a handful of generic GI/general conditions won almost
    every multi-symptom query outright, or won ties by nothing more principled than
    declaration order, simply because they happen to be tagged with the most common
    symptoms - not because they were actually the better match for what was reported. A
    condition still ranks higher for matching *more* of the reported symptoms; it just no
    longer wins by matching symptoms that are weak evidence on their own.

    Returns `[]` when nothing overlaps, which is the honest answer for a set of symptoms
    this knowledge base doesn't cover - `app.triage.assessment` falls back to no
    explanations at all rather than force a match.
    """
    scores: dict[str, float] = {}
    for symptom_id in present_symptom_ids:
        matches = _BY_SYMPTOM.get(symptom_id, [])
        if not matches:
            continue
        weight = 1.0 / len(matches)
        for condition in matches:
            scores[condition.id] = scores.get(condition.id, 0.0) + weight

    ranked_ids = sorted(scores, key=lambda cid: -scores[cid])
    by_id = {c.id: c for c in CONDITIONS}
    return [by_id[cid] for cid in ranked_ids[:limit]]


__all__ = ["CONDITIONS", "Condition", "matching_conditions"]
