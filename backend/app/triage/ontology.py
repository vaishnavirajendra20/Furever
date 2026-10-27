"""The symptom ontology - the fixed vocabulary the conversation is built from.

PROJECT_ROADMAP.md Part 9 task 1 calls this "the structured backbone that keeps the
conversation from becoming freeform chat." Every question the state machine can ask
resolves to one of these IDs; nothing here is invented at conversation time.

Red-flag symptoms are the ones from task 2's list. Two of them are deliberately gated on a
*combination* rather than firing alone - see the module docstring in `app.triage.red_flags`
for why, and flag both for veterinarian review before any public exposure per the roadmap's
own suggestion (Part 9, Potential Problems).

**A third judgement call, added 2026-09-10, flagged for the same review:**
`possible_bite_or_scratch_from_unknown_animal` is a *benign*-tier symptom, not a red flag -
deliberately, even though a bite from a wild or unvaccinated-status animal is a genuine
rabies-exposure concern. Its severity weight (0.75) sits above `_URGENT_24H_THRESHOLD`
(`app.triage.red_flags`) specifically so it floors urgency at "see a vet within 24 hours"
on its own, regardless of what else is reported - rabies exposure needs prompt professional
follow-up, but a fresh bite with no current symptoms is not the same kind of "go to the ER
right now" situation as an active seizure or bloat, and forcing `EMERGENCY_NOW` would have
meant growing the protected red-flag engine (`app.triage.red_flags`) and its 43-scenario
safety harness for a judgement call nobody with veterinary training has reviewed. If that
review concludes otherwise, this is the symptom to promote into a full red flag.
"""

from __future__ import annotations

from app.schemas.triage import BodySystem, RedFlagCategory, Symptom

_RED_FLAGS: list[Symptom] = [
    Symptom(
        id="distended_abdomen",
        label="Distended / bloated abdomen",
        lay_description="Their belly looks swollen or bigger than usual, especially if it's tight or hard to the touch.",
        body_system=BodySystem.GASTROINTESTINAL,
        severity_weight=0.9,
        is_red_flag=True,
        red_flag_category=RedFlagCategory.BLOAT_GDV,
    ),
    Symptom(
        id="unproductive_retching",
        label="Retching without producing anything",
        lay_description="They're trying to vomit - heaving or gagging - but little or nothing comes up.",
        body_system=BodySystem.GASTROINTESTINAL,
        severity_weight=0.9,
        is_red_flag=True,
        red_flag_category=RedFlagCategory.BLOAT_GDV,
    ),
    Symptom(
        id="collapse",
        label="Collapse / unable to stand",
        lay_description="They suddenly went down and can't get up, or are too weak to stand.",
        body_system=BodySystem.NEUROLOGICAL,
        severity_weight=1.0,
        is_red_flag=True,
        red_flag_category=RedFlagCategory.COLLAPSE,
    ),
    Symptom(
        id="seizure",
        label="Seizure",
        lay_description="Uncontrolled shaking, paddling, or convulsing, possibly with loss of consciousness.",
        body_system=BodySystem.NEUROLOGICAL,
        severity_weight=1.0,
        is_red_flag=True,
        red_flag_category=RedFlagCategory.SEIZURE,
    ),
    Symptom(
        id="respiratory_distress",
        label="Laboured or open-mouth breathing",
        lay_description="Breathing hard, fast, or with obvious effort even while resting, or breathing with mouth open and not just panting from heat/exercise.",
        body_system=BodySystem.RESPIRATORY,
        severity_weight=0.95,
        is_red_flag=True,
        red_flag_category=RedFlagCategory.RESPIRATORY_DISTRESS,
    ),
    Symptom(
        id="pale_or_blue_gums",
        label="Pale, white, or blue gums",
        lay_description="Lift their lip and look at the gums - they look pale, white, grey, or bluish instead of pink.",
        body_system=BodySystem.CARDIOVASCULAR,
        severity_weight=0.95,
        is_red_flag=True,
        red_flag_category=RedFlagCategory.PALE_OR_BLUE_GUMS,
    ),
    Symptom(
        id="suspected_toxin_ingestion",
        label="Possible ingestion of something toxic",
        lay_description="They may have eaten chocolate, xylitol (in sugar-free gum/sweets), grapes or raisins, antifreeze, rat poison, or a human medication.",
        body_system=BodySystem.GASTROINTESTINAL,
        severity_weight=0.9,
        is_red_flag=True,
        red_flag_category=RedFlagCategory.TOXIN_INGESTION,
    ),
    Symptom(
        id="major_trauma",
        label="Major trauma",
        lay_description="Hit by a vehicle, a fall from height, or another serious impact.",
        body_system=BodySystem.TRAUMA,
        severity_weight=1.0,
        is_red_flag=True,
        red_flag_category=RedFlagCategory.MAJOR_TRAUMA,
    ),
    Symptom(
        id="unable_to_urinate",
        label="Straining to urinate with little or no result",
        lay_description="Repeatedly trying to pee, especially straining, but producing little or nothing.",
        body_system=BodySystem.UROGENITAL,
        severity_weight=0.9,
        is_red_flag=True,
        red_flag_category=RedFlagCategory.URINARY_OBSTRUCTION,
    ),
    Symptom(
        id="difficulty_giving_birth",
        label="Difficulty giving birth",
        lay_description="Straining hard for over an hour without a puppy arriving, or a long gap between puppies with continued straining.",
        body_system=BodySystem.REPRODUCTIVE,
        severity_weight=0.9,
        is_red_flag=True,
        red_flag_category=RedFlagCategory.DYSTOCIA,
    ),
    Symptom(
        id="suspected_heatstroke",
        label="Suspected heatstroke",
        lay_description="Heavy panting, drooling, wobbliness, or collapse after heat exposure, often with bright red gums.",
        body_system=BodySystem.GENERAL,
        severity_weight=0.9,
        is_red_flag=True,
        red_flag_category=RedFlagCategory.HEATSTROKE,
    ),
    Symptom(
        id="uncontrolled_bleeding",
        label="Uncontrolled bleeding",
        lay_description="Bleeding that hasn't slowed after several minutes of firm pressure, or a large amount of blood.",
        body_system=BodySystem.TRAUMA,
        severity_weight=0.95,
        is_red_flag=True,
        red_flag_category=RedFlagCategory.UNCONTROLLED_BLEEDING,
    ),
    Symptom(
        id="sudden_neurological_signs",
        label="Sudden neurological signs",
        lay_description="Sudden stumbling, disorientation, a head tilt, sudden blindness, or paralysis in one or more legs.",
        body_system=BodySystem.NEUROLOGICAL,
        severity_weight=0.95,
        is_red_flag=True,
        red_flag_category=RedFlagCategory.NEUROLOGICAL_SIGNS,
    ),
    Symptom(
        id="vomiting_repeated",
        label="Repeated vomiting",
        lay_description="Vomited more than once or twice in a short period.",
        body_system=BodySystem.GASTROINTESTINAL,
        severity_weight=0.6,
        # Not a red flag on its own - see app.triage.red_flags for the puppy-age combination
        # that promotes this to PROTRACTED_PUPPY_VOMITING.
        is_red_flag=False,
    ),
]

_BENIGN: list[Symptom] = [
    Symptom(
        id="vomiting_occasional",
        label="Vomited once",
        lay_description="Brought up food or bile a single time.",
        body_system=BodySystem.GASTROINTESTINAL,
        severity_weight=0.25,
    ),
    Symptom(
        id="diarrhea",
        label="Diarrhoea",
        lay_description="Loose or watery stool.",
        body_system=BodySystem.GASTROINTESTINAL,
        severity_weight=0.3,
    ),
    Symptom(
        id="decreased_appetite",
        label="Eating less than usual",
        lay_description="Skipped a meal or is eating noticeably less than normal.",
        body_system=BodySystem.GENERAL,
        severity_weight=0.3,
    ),
    Symptom(
        id="lethargy_mild",
        label="Low energy",
        lay_description="Sleeping more or less interested in play/walks than usual, but still responsive.",
        body_system=BodySystem.GENERAL,
        severity_weight=0.35,
    ),
    Symptom(
        id="itching_scratching",
        label="Itching or scratching",
        lay_description="Scratching, licking, or chewing at their skin more than usual.",
        body_system=BodySystem.DERMATOLOGICAL,
        severity_weight=0.15,
    ),
    Symptom(
        id="limping",
        label="Limping",
        lay_description="Favouring one leg or not putting full weight on it while walking.",
        body_system=BodySystem.MUSCULOSKELETAL,
        severity_weight=0.4,
    ),
    Symptom(
        id="coughing_mild",
        label="Occasional coughing",
        lay_description="An occasional cough, not constant and not laboured breathing.",
        body_system=BodySystem.RESPIRATORY,
        severity_weight=0.35,
    ),
    Symptom(
        id="excessive_thirst",
        label="Drinking a lot more than usual",
        lay_description="Noticeably increased thirst or water bowl refills.",
        body_system=BodySystem.GENERAL,
        severity_weight=0.3,
    ),
    Symptom(
        id="skin_lump",
        label="A new lump or bump",
        lay_description="Found a new lump, bump, or swelling under the skin.",
        body_system=BodySystem.DERMATOLOGICAL,
        severity_weight=0.3,
    ),
    Symptom(
        id="bad_breath",
        label="Unusually bad breath",
        lay_description="Breath smells notably worse than usual.",
        body_system=BodySystem.GENERAL,
        severity_weight=0.1,
    ),
    # -- added 2026-09-10, so infectious/zoonotic disease (rabies especially) has real
    # symptoms to attach to - see app.triage.conditions for why these were missing before.
    Symptom(
        id="unusual_behavior_or_aggression",
        label="Sudden change in behavior or temperament",
        lay_description=(
            "Acting noticeably different from their normal self - unusually aggressive or "
            "irritable, unusually fearful or withdrawn, or unusually clingy or overly "
            "friendly for this dog."
        ),
        body_system=BodySystem.NEUROLOGICAL,
        severity_weight=0.4,
    ),
    Symptom(
        id="hypersalivation_or_difficulty_swallowing",
        label="Excessive drooling or trouble swallowing",
        lay_description=(
            "Drooling far more than usual, or seeming unable or unwilling to swallow - "
            "food, water, or even their own saliva."
        ),
        body_system=BodySystem.GASTROINTESTINAL,
        severity_weight=0.45,
    ),
    Symptom(
        id="bloody_stool_or_vomit",
        label="Blood in vomit or stool",
        lay_description=(
            "Fresh red blood in vomit or stool, or stool that looks black and tarry."
        ),
        body_system=BodySystem.GASTROINTESTINAL,
        severity_weight=0.7,
    ),
    Symptom(
        id="possible_bite_or_scratch_from_unknown_animal",
        label="Bitten or scratched by a wild, stray, or unknown-vaccination animal",
        lay_description=(
            "Was bitten or scratched by a wild animal, a stray, or another animal whose "
            "rabies-vaccination status you don't know - even if there's no obvious wound "
            "and your dog seems completely fine right now."
        ),
        body_system=BodySystem.GENERAL,
        severity_weight=0.75,
    ),
    # -- added 2026-09-16, at the project owner's request for broader illness coverage. Each
    # of these gives at least one otherwise-uncovered condition in app.triage.conditions
    # something real to attach to - see that module's own "expanded 2026-09-16" section.
    # All benign-tier by design (confirmed with the project owner): none of this pass may
    # introduce a new red flag, since that is a judgement call needing veterinary review
    # this project can't provide - see the module docstring above and app.triage.red_flags.
    Symptom(
        id="eye_discharge_redness_or_squinting",
        label="Eye discharge, redness, or squinting",
        lay_description=(
            "One or both eyes look red, cloudy, or watery/goopy, or your dog is squinting "
            "or keeping an eye partly closed."
        ),
        body_system=BodySystem.GENERAL,
        severity_weight=0.4,
    ),
    Symptom(
        id="nasal_discharge_or_sneezing",
        label="Nasal discharge or frequent sneezing",
        lay_description="Runny or discharging nose, or sneezing more than the occasional one-off.",
        body_system=BodySystem.RESPIRATORY,
        severity_weight=0.3,
    ),
    Symptom(
        id="increased_urination_frequency",
        label="Urinating more often than usual",
        lay_description=(
            "Asking to go out to urinate more often, or producing more urine than usual - "
            "distinct from straining with little result."
        ),
        body_system=BodySystem.UROGENITAL,
        severity_weight=0.35,
    ),
    Symptom(
        id="blood_in_urine",
        label="Blood in the urine",
        lay_description="Urine looks pink, red, or has visible blood in it.",
        body_system=BodySystem.UROGENITAL,
        severity_weight=0.55,
    ),
    Symptom(
        id="straining_or_infrequent_bowel_movements",
        label="Straining or infrequent bowel movements",
        lay_description="Straining to pass stool, or hasn't passed stool as often as usual.",
        body_system=BodySystem.GASTROINTESTINAL,
        severity_weight=0.3,
    ),
    Symptom(
        id="scooting_or_licking_rear_end",
        label="Scooting or licking their rear end",
        lay_description="Dragging their bottom along the ground, or licking/biting at that area more than usual.",
        body_system=BodySystem.GASTROINTESTINAL,
        severity_weight=0.15,
    ),
    Symptom(
        id="regurgitation_or_difficulty_eating",
        label="Regurgitating food or trouble eating",
        lay_description=(
            "Brings up undigested food with little effort shortly after eating (different "
            "from vomiting, which usually involves heaving/retching), or seems to have "
            "trouble or pain while eating."
        ),
        body_system=BodySystem.GASTROINTESTINAL,
        severity_weight=0.45,
    ),
    Symptom(
        id="hair_loss_or_flaky_skin",
        label="Hair loss or flaky/scaly skin",
        lay_description="Bald patches, thinning coat, or noticeably flaky or scaly skin.",
        body_system=BodySystem.DERMATOLOGICAL,
        severity_weight=0.2,
    ),
    Symptom(
        id="stiffness_after_rest_or_reluctance_to_move",
        label="Stiffness after resting, or reluctance to move",
        lay_description=(
            "Slow or stiff getting up after lying down, or newly reluctant to do things "
            "like jump onto furniture or climb stairs - not the same as favouring one "
            "specific leg."
        ),
        body_system=BodySystem.MUSCULOSKELETAL,
        severity_weight=0.35,
    ),
    Symptom(
        id="swollen_or_painful_joint",
        label="A swollen or painful joint",
        lay_description="A joint looks swollen, feels warm, or your dog reacts to it being touched.",
        body_system=BodySystem.MUSCULOSKELETAL,
        severity_weight=0.45,
    ),
    Symptom(
        id="unexplained_weight_loss",
        label="Unexplained weight loss",
        lay_description="Noticeably lost weight without a diet change or increased exercise.",
        body_system=BodySystem.GENERAL,
        severity_weight=0.45,
    ),
    Symptom(
        id="unexplained_weight_gain",
        label="Unexplained weight gain",
        lay_description="Noticeably gained weight without a diet change.",
        body_system=BodySystem.GENERAL,
        severity_weight=0.25,
    ),
    Symptom(
        id="reproductive_discharge_or_swelling",
        label="Reproductive-area discharge or swelling",
        lay_description=(
            "Unusual discharge from the vulva or penis, or noticeable swelling in that "
            "area, outside of a normal heat cycle."
        ),
        body_system=BodySystem.REPRODUCTIVE,
        severity_weight=0.5,
    ),
    Symptom(
        id="fever_or_shivering",
        label="Fever or shivering",
        lay_description="Feels unusually hot, has a measured fever, or is shivering without an obvious reason.",
        body_system=BodySystem.GENERAL,
        severity_weight=0.45,
    ),
    Symptom(
        id="swollen_lymph_nodes",
        label="Swollen glands or lymph nodes",
        lay_description="New, firm, or enlarged lumps under the jaw, in front of the shoulders, or behind the knees.",
        body_system=BodySystem.GENERAL,
        severity_weight=0.4,
    ),
    Symptom(
        id="yellow_eyes_or_gums",
        label="Yellow eyes, gums, or skin",
        lay_description="The whites of the eyes, gums, or skin have a yellow tint.",
        body_system=BodySystem.GENERAL,
        severity_weight=0.65,
    ),
    Symptom(
        id="nosebleed_or_unusual_bleeding",
        label="Nosebleed or unusual bleeding",
        lay_description="Bleeding from the nose, unexplained bruising, or bleeding that is unusual for your dog.",
        body_system=BodySystem.GENERAL,
        severity_weight=0.65,
    ),
]

ONTOLOGY: dict[str, Symptom] = {s.id: s for s in [*_RED_FLAGS, *_BENIGN]}

RED_FLAG_SYMPTOM_IDS: frozenset[str] = frozenset(s.id for s in _RED_FLAGS if s.is_red_flag)

# Fixed presentation order, distinct from the frozenset above - the emergency screen and
# history-taking need a stable, reproducible order to walk through; a set does not have one.
RED_FLAG_SCREEN_ORDER: tuple[str, ...] = tuple(s.id for s in _RED_FLAGS if s.is_red_flag)
BENIGN_HISTORY_ORDER: tuple[str, ...] = tuple(s.id for s in _BENIGN)


def get_symptom(symptom_id: str) -> Symptom:
    try:
        return ONTOLOGY[symptom_id]
    except KeyError:
        raise KeyError(f"{symptom_id!r} is not in the symptom ontology") from None


__all__ = [
    "BENIGN_HISTORY_ORDER",
    "ONTOLOGY",
    "RED_FLAG_SCREEN_ORDER",
    "RED_FLAG_SYMPTOM_IDS",
    "get_symptom",
]
