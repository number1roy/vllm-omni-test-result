"""Restore the inherited import path for the relocated upstream class."""


def install():
    import vllm.v1.worker.gpu_worker as worker
    from vllm.distributed.pp_transport import AsyncIntermediateTensors

    worker.AsyncIntermediateTensors = AsyncIntermediateTensors
