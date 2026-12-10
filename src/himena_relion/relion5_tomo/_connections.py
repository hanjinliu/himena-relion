from pathlib import Path
import logging
from starfile_rs import read_star
from himena_relion.relion5 import _builtins as _spa
from himena_relion.relion5._connections import (
    get_nr_iter,
    mask_create_search_halfmap,
    run_class001_last_iter,
    inherit_particle_diameter,
    inherit_mask,
)
from himena_relion.relion5_tomo import _builtins as _tomo
from himena_relion._job_dir import JobDirectory
from himena_relion._job_class import connect_jobs
from himena_relion._utils import strip_helical_suffix
from himena_relion.consts import YES, NO
from himena_relion.schemas import OptimisationSetModel, TomogramsGroupModel

_LOGGER = logging.getLogger(__name__)

OPTIMISATION_SET_STAR = "optimisation_set.star"


def _pixel_size_from_opt_star(path: Path) -> float:
    _opt = OptimisationSetModel.validate_file(path)
    _tomo = _opt.read_tomogram_model()
    return _tomo.original_pixel_size.mean()


def _pixel_size_from_tomogram_star(path: Path) -> float:
    _tomo = TomogramsGroupModel.validate_file(path)
    return _tomo.original_pixel_size.mean()


def _denoise_model_path(path: Path) -> str | None:
    job_dir = JobDirectory(path)
    return job_dir.job_normal_id() + "denoising_model.tar.gz"


def _subtomo_diameter_a(path: Path) -> float:
    """Extract particle diameter A from the job directory path."""
    # don't use optimisation_set.star because it may not be generated yet.
    diameter_pix = _subtomo_diameter_pix(path)
    try:
        pix_size = _pixel_size_from_opt_star(path / OPTIMISATION_SET_STAR)
        diameter_a = diameter_pix * pix_size
    except Exception:
        _LOGGER.warning(
            "Failed to extract pixel size, using default diameter", exc_info=True
        )
        diameter_a = 200.0  # default value
    return round(diameter_a, 1)


def _recon_diameter_a(path: Path) -> float:
    """Extract particle diameter A from the job directory path."""
    diameter_pix = _subtomo_diameter_pix(path)
    jobdir = JobDirectory(path)
    params = jobdir.get_job_params_as_dict()
    is_direct_input = params.get("in_optimisation", "").strip() == ""
    try:
        if is_direct_input:
            pix_size = _pixel_size_from_tomogram_star(params["in_tomograms"])
        else:
            pix_size = _pixel_size_from_opt_star(params["in_optimisation"])
        diameter_a = diameter_pix * pix_size
    except Exception:
        _LOGGER.warning(
            "Failed to extract pixel size, using default diameter", exc_info=True
        )
        diameter_a = 200.0  # default value
    return round(diameter_a, 1)


def _always_true(path: Path) -> bool:
    return True


def _should_do_fourier(path: Path) -> bool:
    if (tilt_series_dir := path.joinpath("tilt_series")).exists():
        for path_star in tilt_series_dir.glob("*.star"):
            if block := read_star(path_star).try_first():
                if "rlnMicrographNameEven" in block.columns:
                    return True
            return False
    return False


def _optimiser_last_iter(path: Path) -> str:
    niter = get_nr_iter(path)
    if niter is None:
        return ""
    return path / f"run_it{niter:03d}_optimiser.star"


def _optimisation_set_last_iter(path: Path) -> str:
    niter = get_nr_iter(path)
    if niter is None:
        return ""
    return path / f"run_it{niter:03d}_optimisation_set.star"


def _inherit_do_helix(path: Path) -> bool | None:
    """Turn on helical reconstruction if it is done in the parent job."""
    if JobDirectory(path).get_job_param("do_helix", NO) == YES:
        return True
    return None


def _inherit_helical_rise(path: Path) -> float | None:
    jobdir = JobDirectory(path)
    params = jobdir.get_job_params_as_dict()
    if params.get("do_helix", "No") != "Yes":
        return None
    try:
        return float(params.get("helical_rise", 0.0))
    except Exception:
        _LOGGER.warning(
            "Failed to extract helical rise, using default value", exc_info=True
        )
        return None


def _inherit_helical_twist(path: Path) -> float | None:
    jobdir = JobDirectory(path)
    params = jobdir.get_job_params_as_dict()
    if params.get("do_helix", "No") != "Yes":
        return None
    try:
        return float(params.get("helical_twist", 0.0))
    except Exception:
        _LOGGER.warning(
            "Failed to extract helical twist, using default value", exc_info=True
        )
        return None


for _MotionCorJob in [_tomo.MotionCorr2TomoJob, _tomo.MotionCorrOwnTomoJob]:
    connect_jobs(
        _tomo.ImportTomoJob,
        _MotionCorJob,
        node_mapping={"tilt_series.star": "input_star_mics"},
    )
    connect_jobs(
        _MotionCorJob,
        _tomo.CtfEstimationTomoJob,
        node_mapping={"corrected_tilt_series.star": "input_star_mics"},
    )
connect_jobs(
    _tomo.ImportTomoMicrographsJob,
    _tomo.CtfEstimationTomoJob,
    node_mapping={"tilt_series.star": "input_star_mics"},
    value_mapping={lambda _: False: "use_given_ps"},
)
connect_jobs(
    _tomo.CtfEstimationTomoJob,
    _tomo.ExcludeTiltJob,
    node_mapping={"tilt_series_ctf.star": "in_tiltseries"},
)
for _AlignJob in [
    _tomo.AlignTiltSeriesImodFiducial,
    _tomo.AlignTiltSeriesImodPatch,
    _tomo.AlignTiltSeriesAreTomo2,
]:
    connect_jobs(
        _tomo.CtfEstimationTomoJob,
        _AlignJob,
        node_mapping={"tilt_series_ctf.star": "in_tiltseries"},
    )
    connect_jobs(
        _tomo.ExcludeTiltJob,
        _AlignJob,
        node_mapping={"selected_tilt_series.star": "in_tiltseries"},
    )
connect_jobs(
    _tomo.AlignTiltSeriesImodFiducial,
    _tomo.ReconstructTomogramJob,
    node_mapping={"aligned_tilt_series.star": "in_tiltseries"},
    value_mapping={_should_do_fourier: "do_fourier"},
)
connect_jobs(
    _tomo.AlignTiltSeriesImodFiducial,
    _tomo.ReconstructHalfTomogramJob,
    node_mapping={"aligned_tilt_series.star": "in_tiltseries"},
)
connect_jobs(
    _tomo.AlignTiltSeriesImodFiducial,
    _tomo.ReconstructTomoByAreTomo2,
    node_mapping={"aligned_tilt_series.star": "in_tiltseries"},
)
connect_jobs(
    _tomo.AlignTiltSeriesImodPatch,
    _tomo.ReconstructTomogramJob,
    node_mapping={"aligned_tilt_series.star": "in_tiltseries"},
)
connect_jobs(
    _tomo.AlignTiltSeriesAreTomo2,
    _tomo.ReconstructTomogramJob,
    node_mapping={"aligned_tilt_series.star": "in_tiltseries"},
)
connect_jobs(
    _tomo.ReconstructHalfTomogramJob,
    _tomo.DenoiseTrain,
    node_mapping={"tomograms.star": "in_tomoset"},
)
connect_jobs(
    _tomo.DenoiseTrain,
    _tomo.DenoisePredict,
    node_mapping={"tomograms.star": "in_tomoset"},
    value_mapping={_denoise_model_path: "care_denoising_model"},
)
connect_jobs(
    _tomo.ReconstructTomogramJob,
    _tomo.PickJob,
    node_mapping={"tomograms.star": "in_tomoset"},
)
connect_jobs(
    _tomo.ReconstructTomoByAreTomo2,
    _tomo.PickJob,
    node_mapping={"tomograms.star": "in_tomoset"},
)
connect_jobs(
    _tomo.DenoisePredict,
    _tomo.PickJob,
    node_mapping={"tomograms.star": "in_tomoset"},
)
connect_jobs(
    _tomo.PickJob,
    _tomo.ExtractParticlesTomoJob,
    node_mapping={OPTIMISATION_SET_STAR: "in_optim.in_optimisation"},
)
connect_jobs(
    _spa.SelectClassesInteractiveJob,
    _tomo.ExtractParticlesTomoJob,
    node_mapping={
        "particles.star": "in_optim.in_particles",
        _spa.SelectClassesInteractiveJob._search_mics: "in_optim.in_tomograms",
        _spa.SelectClassesInteractiveJob._search_trajs: "in_optim.in_trajectories",
    },
)
connect_jobs(
    _spa.SelectClassesInteractiveJob,
    _tomo.ReconstructParticlesJob,
    node_mapping={
        "particles.star": "in_optim.in_particles",
        _spa.SelectClassesInteractiveJob._search_mics: "in_optim.in_tomograms",
        _spa.SelectClassesInteractiveJob._search_trajs: "in_optim.in_trajectories",
    },
)
connect_jobs(
    _spa.SelectClassesInteractiveJob,
    _tomo.InitialModelTomoJob,
    node_mapping={
        "particles.star": "in_optim.in_particles",
        _spa.SelectClassesInteractiveJob._search_mics: "in_optim.in_tomograms",
        _spa.SelectClassesInteractiveJob._search_trajs: "in_optim.in_trajectories",
    },
)
connect_jobs(
    _spa.SelectClassesInteractiveJob,
    _tomo.Refine3DTomoJob,
    node_mapping={
        "particles.star": "in_optim.in_particles",
        _spa.SelectClassesInteractiveJob._search_mics: "in_optim.in_tomograms",
        _spa.SelectClassesInteractiveJob._search_trajs: "in_optim.in_trajectories",
    },
)
connect_jobs(
    _spa.SelectRemoveDuplicatesJob,
    _tomo.ReconstructParticlesJob,
    node_mapping={"particles.star": "in_optim.in_particles"},
)
connect_jobs(
    _spa.SelectRemoveDuplicatesJob,
    _tomo.ExtractParticlesTomoJob,
    node_mapping={"particles.star": "in_optim.in_particles"},
)
connect_jobs(
    _tomo.PickJob,
    _spa.SelectSplitJob,
    node_mapping={"particles.star": "fn_data"},
)
connect_jobs(
    _tomo.ExtractParticlesTomoJob,
    _tomo.InitialModelTomoJob,
    node_mapping={
        OPTIMISATION_SET_STAR: "in_optim.in_optimisation",
    },
    value_mapping={
        _subtomo_diameter_a: "particle_diameter",
    },
)
connect_jobs(
    _tomo.ExtractParticlesTomoJob,
    _tomo.Refine3DTomoJob,
    node_mapping={
        OPTIMISATION_SET_STAR: "in_optim.in_optimisation",
    },
    value_mapping={
        _subtomo_diameter_a: "particle_diameter",
    },
)
connect_jobs(
    _tomo.ExtractParticlesTomoJob,
    _spa.SelectDiscardJob,
    node_mapping={"particles.star": "fn_data"},
)


def _subtomo_binning(path: Path) -> int:
    jobdir = JobDirectory(path)
    return int(jobdir.get_job_param("binning"))


def _subtomo_box_size(path: Path) -> int:
    """Extract box size from the job directory path."""
    jobdir = JobDirectory(path)
    return int(jobdir.get_job_param("box_size"))


def _subtomo_crop_size(path: Path) -> int:
    """Extract crop size from the job directory path."""
    jobdir = JobDirectory(path)
    return int(jobdir.get_job_param("crop_size"))


def _subtomo_diameter_pix(path: Path) -> float:
    size = _subtomo_crop_size(path)
    if size < 0:
        size = _subtomo_box_size(path)
    return _subtomo_binning(path) * size


connect_jobs(
    _tomo.ExtractParticlesTomoJob,
    _tomo.ReconstructParticlesJob,
    node_mapping={
        OPTIMISATION_SET_STAR: "in_optim.in_optimisation",
    },
    value_mapping={
        _subtomo_binning: "binning",
        _subtomo_box_size: "box_size",
        _subtomo_crop_size: "crop_size",
    },
)

for class3d_job in [_tomo.Class3DTomoJob, _tomo.Class3DNoAlignmentTomoJob]:
    connect_jobs(
        _tomo.ExtractParticlesTomoJob,
        class3d_job,
        node_mapping={
            OPTIMISATION_SET_STAR: "in_optim.in_optimisation",
        },
        value_mapping={
            _subtomo_diameter_a: "particle_diameter",
        },
    )
    connect_jobs(
        _tomo.InitialModelTomoJob,
        class3d_job,
        node_mapping={
            OPTIMISATION_SET_STAR: "in_optim.in_optimisation",
            "initial_model.mrc": "fn_ref",
        },
        value_mapping={
            inherit_particle_diameter: "particle_diameter",
        },
    )
    connect_jobs(
        class3d_job,
        _spa.SelectClassesInteractiveJob,
        node_mapping={_optimiser_last_iter: "fn_model"},
    )
    connect_jobs(
        class3d_job,
        _tomo.Refine3DTomoJob,
        node_mapping={
            "run_optimisation_set.star": "in_optim.in_optimisation",
            run_class001_last_iter: "fn_ref",
        },
        value_mapping={
            inherit_particle_diameter: "particle_diameter",
            inherit_mask: "fn_mask",
        },
    )
    connect_jobs(
        _tomo.ReconstructParticlesJob,
        class3d_job,
        node_mapping={
            _tomo.ReconstructParticlesJob.get_optimisation_set: "in_optim.in_optimisation",
            _tomo.ReconstructParticlesJob.get_particles: "in_optim.in_particles",
            _tomo.ReconstructParticlesJob.get_tomoset: "in_optim.in_tomograms",
            _tomo.ReconstructParticlesJob.get_trajectory: "in_optim.in_trajectories",
            "merged.mrc": "fn_ref",
        },
        value_mapping={
            _recon_diameter_a: "particle_diameter",
            _always_true: "ref_correct_greyscale",
            _inherit_do_helix: "do_helix",
            _inherit_helical_rise: "helical_rise_initial",
            _inherit_helical_twist: "helical_twist_initial",
        },
    )
    connect_jobs(
        _tomo.Refine3DTomoJob,
        class3d_job,
        node_mapping={
            "run_optimisation_set.star": "in_optim.in_optimisation",
            "run_class001.mrc": "fn_ref",
        },
        value_mapping={
            inherit_particle_diameter: "particle_diameter",
            inherit_mask: "fn_mask",
            _always_true: "ref_correct_greyscale",
        },
    )

connect_jobs(
    _tomo.InitialModelTomoJob,
    _tomo.Refine3DTomoJob,
    node_mapping={
        _optimisation_set_last_iter: "in_optim.in_optimisation",
        "initial_model.mrc": "fn_ref",
    },
    value_mapping={
        inherit_particle_diameter: "particle_diameter",
    },
)

connect_jobs(
    _tomo.Refine3DTomoJob,
    _spa.SelectRemoveDuplicatesJob,
    node_mapping={"run_data.star": "fn_data"},
)
# *** -> Mask creation
connect_jobs(
    _tomo.InitialModelTomoJob,
    _spa.MaskCreationJob,
    node_mapping={"initial_model.mrc": "fn_in"},
)
connect_jobs(
    _tomo.Refine3DTomoJob,
    _spa.MaskCreationJob,
    node_mapping={"run_class001.mrc": "fn_in"},
)
connect_jobs(
    _tomo.ReconstructParticlesJob,
    _spa.MaskCreationJob,
    node_mapping={"merged.mrc": "fn_in"},
)
connect_jobs(
    _tomo.ReconstructParticlesJob,
    _tomo.ExtractParticlesTomoJob,
    node_mapping={OPTIMISATION_SET_STAR: "in_optim.in_optimisation"},
    value_mapping={
        _subtomo_binning: "binning",
        _subtomo_box_size: "box_size",
        _subtomo_crop_size: "crop_size",
    },
)

connect_jobs(
    _tomo.ReconstructParticlesJob,
    _tomo.Refine3DTomoJob,
    node_mapping={
        _tomo.ReconstructParticlesJob.get_optimisation_set: "in_optim.in_optimisation",
        _tomo.ReconstructParticlesJob.get_particles: "in_optim.in_particles",
        _tomo.ReconstructParticlesJob.get_tomoset: "in_optim.in_tomograms",
        _tomo.ReconstructParticlesJob.get_trajectory: "in_optim.in_trajectories",
        "merged.mrc": "fn_ref",
    },
    value_mapping={
        _recon_diameter_a: "particle_diameter",
        _always_true: "ref_correct_greyscale",
        _inherit_do_helix: "do_helix",
        _inherit_helical_rise: "helical_rise_initial",
        _inherit_helical_twist: "helical_twist_initial",
    },
)


def _mask_for_postprocess(path: Path) -> str | None:
    job_dir = JobDirectory(path)
    for p in job_dir.parent_jobs():
        type_label = p.job_type_label()
        if type_label.startswith(("relion.framealigntomo", "relion.ctfrefinetomo")):
            if mask_path := p.get_job_param("in_refmask", "").strip():
                return mask_path
        elif type_label.startswith("relion.refine3d"):
            if mask_path := p.get_job_param("fn_mask", "").strip():
                return mask_path
    return None


connect_jobs(
    _tomo.ReconstructParticlesJob,
    _tomo.PostProcessTomoJob,
    node_mapping={
        "half1.mrc": "fn_in",
        _mask_for_postprocess: "fn_mask",
    },
)
connect_jobs(
    _tomo.Refine3DTomoJob,
    _tomo.PostProcessTomoJob,
    node_mapping={"run_half1_class001_unfil.mrc": "fn_in"},
    value_mapping={inherit_mask: "fn_mask"},
)

connect_jobs(
    _tomo.Refine3DTomoJob,
    _spa.LocalResolutionResmapJob,
    node_mapping={"run_half1_class001_unfil.mrc": "fn_in"},
    value_mapping={
        inherit_mask: "fn_mask",
    },
)
connect_jobs(
    _tomo.Refine3DTomoJob,
    _spa.LocalResolutionOwnJob,
    node_mapping={"run_half1_class001_unfil.mrc": "fn_in"},
    value_mapping={
        inherit_mask: "fn_mask",
    },
)
connect_jobs(
    _tomo.ReconstructParticlesJob,
    _spa.LocalResolutionResmapJob,
    node_mapping={"half1.mrc": "fn_in"},
)
connect_jobs(
    _tomo.ReconstructParticlesJob,
    _spa.LocalResolutionOwnJob,
    node_mapping={"half1.mrc": "fn_in"},
)


def _mask_create_search_optim(path: Path) -> str | None:
    parents = JobDirectory(path).parent_jobs()
    for p in parents:
        match strip_helical_suffix(p.job_type_label()):
            case "relion.refine3d.tomo":
                params = p.get_job_params_as_dict()
                if optim_path := params.get("in_optimisation", None):
                    return optim_path
            case "relion.reconstructparticletomo":
                if out := _tomo.ReconstructParticlesJob.get_optimisation_set(p.path):
                    return out
    return None


connect_jobs(
    _spa.MaskCreationJob,
    _tomo.PostProcessTomoJob,
    node_mapping={
        mask_create_search_halfmap: "fn_in",
        "mask.mrc": "fn_mask",
    },
)


def _postprocess_search_optim(path: Path) -> str | None:
    parents = JobDirectory(path).parent_jobs()
    for p in parents:
        match strip_helical_suffix(p.job_type_label()):
            case "relion.refine3d.tomo":
                optim_path = p.path / "run_optimisation_set.star"
                return str(optim_path)
            case "relion.reconstructparticletomo":
                if out := _tomo.ReconstructParticlesJob.get_optimisation_set(p.path):
                    return out
            case "relion.maskcreate":
                if out := _mask_create_search_optim(p.path):
                    return out
    return None


def postprocess_search_halfmaps(path: Path) -> str | None:
    job_dir = JobDirectory(path)
    parents = job_dir.parent_jobs()
    if half_path := job_dir.get_job_param("fn_in", "").strip():
        return half_path
    for p in parents:
        type_label = p.job_type_label()
        if type_label.startswith("relion.refine3d"):
            half_map_path = p.path / "run_half1_class001_unfil.mrc"
            return str(half_map_path)
        elif type_label.startswith("relion.maskcreate"):
            if out := mask_create_search_halfmap(p.path):
                return out
        elif type_label.startswith("relion.reconstructparticletomo"):
            half_map_path = p.path / "half1.mrc"
            return str(half_map_path)
    return None


def postprocess_search_refmask(path: Path) -> str | None:
    job_dir = JobDirectory(path)
    if mask_path := job_dir.get_job_param("fn_mask", "").strip():
        return mask_path
    parents = job_dir.parent_jobs()
    for p in parents:
        type_label = p.job_type_label()
        if type_label.startswith("relion.maskcreate"):
            mask_path = p.path / "mask.mrc"
            if mask_path.exists():
                return str(mask_path)
        elif type_label.startswith("relion.refine3d"):
            if mask_path := p.get_job_params_as_dict().get("fn_mask", None):
                return mask_path
    return None


def refinement_cycle_search_size(path: Path) -> int | None:
    job_dir = JobDirectory(path)
    parents = job_dir.parent_jobs()
    recon_job = None
    for p1 in parents:
        if p1.job_type_label().startswith("relion.postprocess"):
            for p2 in p1.parent_jobs():
                if p2.job_type_label().startswith("relion.reconstructparticletomo"):
                    recon_job = p2
                    break
        elif p1.job_type_label().startswith("relion.reconstructparticletomo"):
            recon_job = p1
            break
    if recon_job is not None:
        params = recon_job.get_job_params_as_dict()
        return params.get("crop_size", params.get("box_size", None))


def _get_box_size(path: Path) -> int | None:
    job_dir = JobDirectory(path)
    params = job_dir.get_job_params_as_dict()
    return params.get("crop_size", params.get("box_size", None))


def _get_crop_size(path: Path) -> int | None:
    return _get_box_size(path)


connect_jobs(
    _tomo.PostProcessTomoJob,
    _tomo.CtfRefineTomoJob,
    node_mapping={
        _postprocess_search_optim: "in_optim.in_optimisation",
        postprocess_search_halfmaps: "in_halfmaps",
        postprocess_search_refmask: "in_refmask",
        "postprocess.star": "in_post",
    },
    value_mapping={
        refinement_cycle_search_size: "box_size",
    },
)
connect_jobs(
    _tomo.CtfRefineTomoJob,
    _tomo.ReconstructParticlesJob,
    node_mapping={OPTIMISATION_SET_STAR: "in_optim.in_optimisation"},
    value_mapping={
        _get_box_size: "box_size",
        _get_crop_size: "crop_size",
    },
)


def _ctfrefine_search_mask(path: Path) -> str | None:
    job_dir = JobDirectory(path)
    return job_dir.get_job_params_as_dict().get("in_refmask", None)


connect_jobs(
    _tomo.CtfRefineTomoJob,
    _tomo.Refine3DTomoJob,
    node_mapping={
        OPTIMISATION_SET_STAR: "in_optim.in_optimisation",
        _ctfrefine_search_mask: "fn_mask",
    },
)
connect_jobs(
    _spa.JoinMoviesJob,
    _tomo.MotionCorr2TomoJob,
    node_mapping={"join_movies.star": "input_star_mics"},
)
connect_jobs(
    _spa.JoinMoviesJob,
    _tomo.MotionCorrOwnTomoJob,
    node_mapping={"join_movies.star": "input_star_mics"},
)

connect_jobs(
    _tomo.PostProcessTomoJob,
    _tomo.FrameAlignTomoJob,
    node_mapping={
        _postprocess_search_optim: "in_optim.in_optimisation",
        postprocess_search_halfmaps: "in_halfmaps",
        postprocess_search_refmask: "in_refmask",
        "postprocess.star": "in_post",
    },
    value_mapping={
        refinement_cycle_search_size: "box_size",
    },
)

connect_jobs(
    _tomo.PostProcessTomoJob,
    _spa.ModelAngeloJob,
    node_mapping={"postprocess_masked.mrc": "fn_map"},
)


def _get_particles_from_frame_align(path: Path) -> str | None:
    job_dir = JobDirectory(path)
    if job_dir.get_job_param("do_motion", NO) == YES:
        return path / "particles.star"
    elif in_opt := job_dir.get_job_param("in_optimisation", ""):
        if (in_opt := job_dir.resolve_path(in_opt)).exists():
            return job_dir.resolve_path(
                OptimisationSetModel.validate_file(in_opt).particles_star
            )
    elif in_parts := job_dir.get_job_param("in_particles", ""):
        return job_dir.resolve_path(in_parts)
    return None


def _get_motion_from_frame_align(path: Path) -> str | None:
    job_dir = JobDirectory(path)
    if job_dir.get_job_param("do_motion", NO) == YES:
        return path / "motion.star"
    else:
        return None


connect_jobs(
    _tomo.FrameAlignTomoJob,
    _tomo.ExtractParticlesTomoJob,
    node_mapping={
        _get_particles_from_frame_align: "in_optim.in_particles",
        "tomograms.star": "in_optim.in_tomograms",
        _get_motion_from_frame_align: "in_optim.in_trajectories",
    },
)

connect_jobs(
    _tomo.FrameAlignTomoJob,
    _tomo.ReconstructParticlesJob,
    node_mapping={OPTIMISATION_SET_STAR: "in_optim.in_optimisation"},
    value_mapping={
        _get_box_size: "box_size",
        _get_crop_size: "crop_size",
    },
)
