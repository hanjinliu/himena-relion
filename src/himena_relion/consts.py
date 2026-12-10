from enum import Enum, StrEnum
from himena.plugins import configure_submenu


class Type:
    RELION_JOB = "relion_job"
    RELION_PIPELINE = "relion_pipeline"
    RELION_TRASH = "relion_trash"


class MenuId:
    RELION = "tools/relion"
    RELION_UTILS = "tools/relion/990_utils"

    RELION_IMPORT_JOB = "tools/relion/000_import"
    RELION_PREPROCESS_JOB = "tools/relion/003_preprocess"
    RELION_PICK_JOB = "tools/relion/100_pick"
    RELION_EXTRACT_JOB = "tools/relion/102_extract"
    RELION_FILTER_PARTICLES_JOB = "tools/relion/110_filter_particles"
    RELION_RECONSTRUCTION_JOB = "tools/relion/400_reconstruction"
    RELION_REFINE_JOB = "tools/relion/500_refine"
    RELION_POSTPROCESS_JOB = "tools/relion/600_postprocess"
    RELION_UTILS_JOB = "tools/relion/900_job_utils"

    RELION_TILT_ALIGN_JOB = "tools/relion/030_tilt_align"
    RELION_TOMO_RECON_JOB = "tools/relion/036_tomo_reconstruction"

    RELION_OTHER_JOB = "tools/relion/999_others"


class RelionJobState(Enum):
    EXIT_SUCCESS = "exit_success"
    EXIT_FAILURE = "exit_failure"
    EXIT_ABORTED = "exit_aborted"
    ABORT_NOW = "abort_now"
    RUNNING = "running"


class FileNames:
    EXIT_SUCCESS = "RELION_JOB_EXIT_SUCCESS"
    EXIT_FAILURE = "RELION_JOB_EXIT_FAILURE"
    EXIT_ABORTED = "RELION_JOB_EXIT_ABORTED"
    ABORT_NOW = "RELION_JOB_ABORT_NOW"
    # Marker file of standard jobs that are run by himena-relion's own implementation
    USE_HIMENA_IMPL = "USE_HIMENA_IMPL"
    # Empty file that requests the pipeline watcher to run the scheduled job even if
    # its inputs are not ready. Removed by the watcher when the job is started.
    RUN_NOW = "HIMENA_RUN_THIS_JOB_NOW"


class RelionNodeTypeLabels:
    TOMO_GROUP_META = "TomogramGroupMetadata"
    PARTICLES_GROUP_META = "ParticleGroupMetadata"
    TOMO_OPT_STAR = "TomoOptimisationSet"
    DENSITY_MAP = "DensityMap"
    MASK = "Mask3D"
    PROCESSED_DATA = "ProcessData"


class ProjectionMode(StrEnum):
    MAX = "max"
    MEAN = "mean"
    SLICE = "slice"


class IntensityMode(StrEnum):
    ORIGINAL = "original"
    DIFF = "diff"


class Plane(StrEnum):
    XY = "xy"
    XZ = "xz"
    YZ = "yz"


NODES_DIR = ".Nodes"
JOB_PIPELINE_STAR = "job_pipeline.star"
DEFAULT_PIPELINE_STAR = "default_pipeline.star"
# The content of default_pipeline.star before the last edit by himena-relion
DEFAULT_PIPELINE_BACKUP = ".himena_default_pipeline_backup.star"
YES = "Yes"
NO = "No"

PIPELINE_NODE_NAME = "rlnPipeLineNodeName"

JOB_ID_MAP = {
    # SPA
    "relion.import.movies": "Import Movies",
    "relion.import.other": "Import Others",
    "relion.motioncorr.motioncor2": "Motion Corr.",
    "relion.motioncorr.own": "Motion Corr.",
    "relion.ctffind.ctffind4": "CTF Estimation",
    "relion.manualpick": "Manual Pick",
    "relion.manualpick.helical": "Helical Manual Pick",
    "relion.autopick.log": "LoG Pick",
    "relion.autopick.ref2d": "Template Pick",
    "relion.autopick.ref3d": "Template Pick 3D",
    "relion.autopick.topaz.train": "Topaz Train",
    "relion.autopick.topaz.pick": "Topaz Pick",
    "relion.extract": "Extract",
    "relion.extract.helical": "Helical Extract",
    "relion.extract.reextract": "Re-extract",
    "relion.extract.reextract.helical": "Helical Re-extract",
    "relion.class2d": "2D Class",
    "relion.class2d.helical": "Helical 2D Class",
    "relion.initialmodel": "Initial Model",
    "relion.refine3d": "Auto Refine",
    "relion.refine3d.helical": "Helical Auto Refine",
    "relion.class3d": "3D Class",
    "relion.class3d.helical": "Helical 3D Class",
    "dynamight": "DynaMight",
    "modelangelo": "ModelAngelo",
    "relion.multibody": "Multi-body Refinement",
    "relion.ctfrefine": "CTF Refine",
    "relion.ctfrefine.anisomag": "CTF Refine (Aniso. Mag.)",
    "relion.polish.train": "Bayesian Polish (Train)",
    "relion.polish": "Bayesian Polish",
    "relion.localres.own": "Local Res.",
    "relion.localres.resmap": "Local Res.",
    "relion.subtract": "Subtract Particles",
    "relion.select.interactive": "Select Class",
    "relion.select.class2dauto": "Class Ranker",
    "relion.select.onvalue": "Select On Value",
    "relion.select.split": "Split Particles",
    "relion.select.discard": "Discard Particles",
    "relion.select.filamentsdendrogram": "Select Filaments",
    "relion.select.removeduplicates": "Remove Duplicates",
    # Tomo
    "relion.importtomo": "Import Tomo",
    "relion.excludetilts": "Exclude Tilts",
    "relion.aligntiltseries": "Align Tilts",
    "relion.reconstructtomograms": "Recon. Tomos",
    "relion.denoisetomo": "Denoise",
    "relion.picktomo": "Manual Pick",
    "relion.pseudosubtomo": "Extract Subtomo",
    "relion.initialmodel.tomo": "Initial Model",
    "relion.refine3d.tomo": "Auto Refine",
    "relion.refine3d.tomo.helical": "Helical Auto Refine",
    "relion.reconstructparticletomo": "Recon. Particles",
    "relion.postprocess": "Post Process",
    "relion.maskcreate": "Create Mask",
    "relion.joinstar.particles": "Join Particles",
    "relion.joinstar.micrographs": "Join Micrographs",
    "relion.joinstar.movies": "Join Movies",
    "relion.framealigntomo": "Frame Align",
    "relion.ctfrefinetomo": "CTF Refine",
}

ARG_NAME_REMAP = [
    ("in_mics", "in_mic"),
    ("in_movies", "in_mov"),
    ("in_parts", "in_part"),
    ("j", "nr_threads"),
]

configure_submenu(MenuId.RELION, "RELION")
configure_submenu(MenuId.RELION_UTILS, "RELION Tools")
configure_submenu(MenuId.RELION_IMPORT_JOB, "Job: Import")
configure_submenu(MenuId.RELION_PREPROCESS_JOB, "Job: Preprocess")
configure_submenu(MenuId.RELION_PICK_JOB, "Job: Pick")
configure_submenu(MenuId.RELION_EXTRACT_JOB, "Job: Extract")
configure_submenu(MenuId.RELION_FILTER_PARTICLES_JOB, "Job: Filter Particles")
configure_submenu(MenuId.RELION_RECONSTRUCTION_JOB, "Job: Reconstruct/Refine")
configure_submenu(MenuId.RELION_UTILS_JOB, "Job: Utilities")
configure_submenu(MenuId.RELION_TILT_ALIGN_JOB, "Job: Tilt Align")
configure_submenu(MenuId.RELION_TOMO_RECON_JOB, "Job: Tomo Reconstruct")
configure_submenu(MenuId.RELION_REFINE_JOB, "Job: High-resolution Refine")
configure_submenu(MenuId.RELION_POSTPROCESS_JOB, "Job: Postprocess")
configure_submenu(MenuId.RELION_OTHER_JOB, "Job: Other Jobs")
