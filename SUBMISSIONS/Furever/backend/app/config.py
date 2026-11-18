"""Application configuration.

Values come from environment variables (optionally via a ``.env`` file at the repo root),
falling back to the defaults below. Every default is chosen for local single-user
development on the machine profiled in PROJECT_STATE.md section 5.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=REPO_ROOT / ".env",
        env_prefix="IVP_",
        extra="ignore",
    )

    app_name: str = "AI-Assisted Dog Identification & Veterinary Support"
    version: str = "0.1.0"
    environment: str = "development"
    debug: bool = True

    # --- HTTP -------------------------------------------------------------------------
    host: str = "127.0.0.1"
    port: int = 8000
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    # --- Storage ----------------------------------------------------------------------
    # Uploads are ephemeral by decision (PROJECT_STATE.md section 4.1). The sweeper
    # deletes anything older than the TTL; sessions are also cleared on explicit end.
    data_dir: Path = REPO_ROOT / "uploads"
    session_ttl_seconds: int = 3600
    max_upload_bytes: int = 15 * 1024 * 1024
    # Registry reference/evidence photos are durable and must never share the ephemeral
    # analysis-session root. Deployments should point this at persistent storage.
    registry_media_dir: Path = REPO_ROOT / "registry_media"
    registry_media_orphan_ttl_seconds: int = 24 * 3600
    private_pet_media_dir: Path = REPO_ROOT / "private_pet_media"
    # Durable storage for preserved veterinary documents (Task 2.3). Unlike data_dir, this
    # is never swept: a visit document is part of the dog's medical record.
    documents_dir: Path = REPO_ROOT / "documents"

    database_url: str = f"sqlite:///{(REPO_ROOT / 'ivp.db').as_posix()}"

    # --- Dog accounts (Part 2, Task 2.1) ------------------------------------------------
    # Signs the bearer tokens issued at login. This is a development default only: a real
    # deployment must set IVP_AUTH_TOKEN_SECRET in the environment, or anyone who can
    # guess the default could forge any dog's token.
    auth_token_secret: str = "dev-insecure-secret-change-me"

    # --- Computer vision (Part 3) -----------------------------------------------------
    # RT-DETR, Apache-2.0 - PROJECT_STATE.md section 4.4 is why this is not YOLO.
    #
    # r50vd over the smaller r18vd, and 0.42 over the usual 0.5, both chosen by measurement
    # on the 45-image fixture set (docs/part3_measurements.md):
    #
    #   r18vd @ 0.35   recall 0.935   count 27/31   IoU 0.865   0.46 s
    #   r50vd @ 0.35   recall 1.000   count 27/31   IoU 0.870   0.82 s
    #   r50vd @ 0.42   recall 1.000   count 28/31   IoU 0.870   0.48 s
    #   r50vd @ 0.50   recall 0.968   count 28/31   IoU 0.870   0.46 s
    #
    # r18vd misses dogs that are heavily occluded or in an unusual pose, which costs the
    # user their whole analysis; r50vd finds them for no measurable latency at this
    # threshold. Below 0.42 it starts inventing extra dogs and `dog_count` suffers.
    detector_model: str = "PekingU/rtdetr_r50vd_coco_o365"
    detector_confidence_threshold: float = 0.42
    # SAM 2.1 tiny. Larger hierarchies do not fit alongside the classifier on 6 GB.
    segmenter_model: str = "facebook/sam2.1-hiera-tiny"
    # Crops keep a margin around the dog: cropping tight to the mask throws away the
    # silhouette context the Part 6 classifier uses (ear tips, tail carriage).
    crop_margin_fraction: float = 0.08
    # Below this mask quality the outline is reported but must not be measured from.
    min_mask_quality: float = 0.35
    # A dog smaller than this share of the frame is flagged SUBJECT_TOO_SMALL. Provisional
    # until Part 6 shows where classifier accuracy actually falls off with subject size.
    min_subject_coverage: float = 0.05
    # Weights and processor configs live here rather than in the user profile, so the
    # project stays self-contained and one delete removes everything it downloaded.
    model_cache_dir: Path = Path(__file__).resolve().parents[1] / ".cache" / "hf"

    # --- Part 4: pose, appearance, depth ------------------------------------------------
    # ViTPose+ small with the AP-10K expert. Chosen by the bake-off in docs/pose_bakeoff.md:
    # it runs on the transformers already in this venv, where DeepLabCut and MMPose both
    # need dependency trees that conflict on Windows. Install friction was a scored
    # criterion, not an excuse.
    # NOT the -small checkpoint. Measured: on vitpose-plus-small the AP-10K expert is
    # broken - it places 1 of 17 landmarks inside the dog's box and collapses neck and
    # tail_base onto the same pixel, which made 20 of 31 real dogs classify as "lying".
    # Only its COCO expert works. The -base checkpoint's AP-10K expert places 14-17 of 17
    # correctly. See docs/pose_bakeoff.md.
    pose_model: str = "usyd-community/vitpose-plus-base"
    # Expert order is COCO, AIC, MPII, AP-10K, APT-36K, COCO-WholeBody. Index 3 is AP-10K,
    # and it changes what the 17 output channels *mean* - see app/cv/pose.py.
    pose_dataset_index: int = 3
    # A landmark below this is treated as absent. Every measurement that needs it then
    # returns None rather than a number derived from a guessed point.
    pose_keypoint_confidence_floor: float = 0.35
    # Fewer confident landmarks than this and the pose is not usable for measurement at all.
    pose_min_confident_keypoints: int = 6
    # Lateral keypoint displacement, as a fraction of body length, before an asymmetry is
    # worth reporting. Deliberately loose: this is an observation for triage context, and a
    # false alarm about a dog's gait is worse than silence.
    asymmetry_threshold: float = 0.12

    # Colour clusters for the CIELAB k-means. 3-5 per the roadmap; 4 is the default because
    # tricolour dogs need three plus background bleed, and more fragments solid coats.
    colour_clusters: int = 4
    # A cluster covering less of the dog than this is noise, not a coat colour.
    colour_min_coverage: float = 0.06
    # Depth Anything V2 Small. GATED - see PROJECT_ROADMAP.md section 5.4. Off by default
    # until the go/no-go experiment justifies it; scripts/depth_experiment.py decides.
    depth_model: str = "depth-anything/Depth-Anything-V2-Small-hf"
    depth_enabled: bool = False
    # Above this foreshortening score the dog is angled toward the camera and length-based
    # ratios stop meaning anything. Calibrated in docs/part4_depth_gate.md.
    foreshortening_threshold: float = 0.35

    # --- Part 6: breed classifier -------------------------------------------------------
    # See MODEL_CARD.md for how this checkpoint was produced, compared against other
    # candidates, calibrated and OOD-thresholded. The checkpoint itself carries its own
    # arch/input_size/temperature/OOD threshold, so this setting is only "which file to
    # load" - swapping the checkpoint, not a code change, is how this project retrains.
    breed_checkpoint_path: Path = REPO_ROOT / "models" / "breed_classifier" / "convnext_tiny_finetuned.pt"
    # How many runner-up breeds to report alongside top_1.
    breed_top_k_alternatives: int = 4

    # --- LLM --------------------------------------------------------------------------
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen2.5:7b-instruct-q4_K_M"
    # Part 9's question selection, explanation generation and free-text symptom extraction
    # use a separate model from the 7B target above, which has never been pulled on this
    # machine (a ~4.7 GB download, tight against the measured 5,602 MB usable VRAM).
    #
    # Started on qwen2.5:0.5b, which handled question selection and explanation generation
    # fine but was measurably unreliable at free-text extraction (app.triage.text_extraction)
    # - a harder task, matching a description against all ~23 candidate symptoms rather than
    # picking from a short list. Measured on five real sentences: it missed unambiguous
    # symptoms ("she collapsed" extracted nothing) and, worse, hallucinated 8+ unrelated
    # symptoms as present - including emergency ones - on input describing no symptoms at
    # all ("he's a good boy and loves the park"). That is not safe over-triage, it is a
    # broken feature: every free-text note would read as an emergency regardless of content.
    #
    # qwen2.5:3b-instruct-q4_K_M (~1.9 GB download, comfortable VRAM fit) fixed this on the
    # same five sentences: correct positive extraction, correctly empty on the no-symptom
    # case, no hallucinated flood. Chosen over jumping straight to the 7B target - a much
    # smaller download that already solved the measured problem. Revisit only if Part 8's
    # own model bake-off suggests unifying on one model - Part 9's roadmap text says "same
    # model as Part 8", which this deliberately isn't (yet).
    triage_llm_model: str = "qwen2.5:3b-instruct-q4_K_M"
    # Used for semantic retrieval over app/triage/conditions.py (app/triage/embeddings.py),
    # not for generation - already pulled locally (274 MB). A real embedding neural network,
    # not a generative model, so app.llm.guard's vision-model check doesn't apply to it.
    embedding_model: str = "nomic-embed-text"
    ollama_timeout_seconds: float = 120.0
    # Short keep-alive so the LLM evicts itself from VRAM between turns. With only
    # 6 GB the CV stack and the LLM cannot be resident at the same time.
    ollama_keep_alive: str = "60s"
    llm_temperature: float = 0.1
    llm_seed: int = 42

    # --- GPU --------------------------------------------------------------------------
    # After releasing the CV models, VRAM in use must fall below this or the pipeline
    # logs a leak warning. Measured baseline lives in HARDWARE_BASELINE.md.
    vram_release_threshold_mb: int = 512
    prefer_gpu: bool = True

    # --- Vet location services (Part 10) -----------------------------------------------
    # Free and keyless (roadmap section 4), which is also why both carry real usage
    # policies that must be honoured rather than merely not-violated - see app/vet/.
    nominatim_base_url: str = "https://nominatim.openstreetmap.org"
    overpass_base_url: str = "https://overpass-api.de/api/interpreter"
    # Nominatim's usage policy requires a descriptive User-Agent identifying the
    # application and a contact address - not optional courtesy, a documented requirement.
    # A placeholder address is fine for local development; a real one is needed before any
    # public deployment sends traffic to the shared public instance.
    vet_contact_email: str = "dev@localhost.example"
    # Nominatim's policy caps shared-instance use at 1 request/second. Overpass's public
    # instance has no single documented number but asks for similarly light use from any
    # one client - rate-limited the same way here rather than assuming it can take more.
    nominatim_min_interval_seconds: float = 1.0
    overpass_min_interval_seconds: float = 1.0
    # Progressive radius expansion (roadmap: "5 km, 15 km, 50 km") - rural areas return
    # nothing at 5 km, and a search should not stop at the first empty ring.
    vet_search_radii_km: tuple[float, ...] = (5.0, 15.0, 50.0)
    # Expansion stops once a ring returns at least this many clinics, rather than always
    # walking to 50 km - a dense city does not need the widest ring searched.
    vet_min_results_before_stopping: int = 3
    vet_max_results: int = 20
    # Clinic locations change slowly (roadmap: "a multi-day TTL is entirely appropriate").
    vet_cache_ttl_seconds: int = 7 * 24 * 3600
    # Geocoding results (address/place -> coordinates) change even more slowly than
    # clinic listings.
    vet_geocode_cache_ttl_seconds: int = 30 * 24 * 3600
    # Rounded to roughly 100 m before being sent anywhere or cached - precise enough for a
    # clinic search, and no more precise than that (roadmap's privacy requirement).
    vet_coordinate_precision: int = 3

    @property
    def upload_dir(self) -> Path:
        return self.data_dir


@lru_cache
def get_settings() -> Settings:
    return Settings()


__all__ = ["REPO_ROOT", "Settings", "get_settings"]
