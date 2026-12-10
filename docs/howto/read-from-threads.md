# Read data from multiple threads

Most of the time that it takes to read Earthdata granules is time spent
waiting for the network. A
[`ThreadPoolExecutor`][concurrent.futures.ThreadPoolExecutor] lets many
requests wait at the same time, so a job that reads many files or many
chunks is usually several times faster with threads.

A common first try is to get temporary S3 credentials once, and then give
them to the tasks. This causes two problems:

- The credentials expire after about one hour. A job that runs for longer
  starts to fail in all threads at the same time.
- If each thread gets its own credentials instead, the job makes one
  request to the `s3credentials` endpoint for each thread, and each thread
  must have a way to log in.

To prevent both problems, don't give credentials to the threads. Give them
one object that supplies credentials. Log in one time in the main thread
before the pool starts, because an interactive login prompt doesn't work
from a worker thread.

=== "rasterio"

    You need only the core of `earthaccess-auth`, with no extras.

    This example computes an NDVI time series. It finds the low-cloud
    Harmonized Landsat Sentinel-2 (HLS) granules of one tile in CMR. Each
    task reads a window from the red and near-infrared GeoTIFFs of one
    granule.

    rasterio keeps the AWS session in a `rasterio.Env`. An `Env` that a
    worker thread opens applies to that thread only. An `Env` that the
    main thread opens sets GDAL options for the whole process, so the
    workers read with its credentials. But those credentials are fixed
    when the `Env` opens, so a long job fails after about one hour. Open
    an `Env` in each task instead, with a session from one shared
    [`S3CredentialManager`][earthaccess_auth.S3CredentialManager].

    ```python
    --8<-- "examples/threads_rasterio.py"
    ```

=== "obstore"

    Requires the `obstore` extra and `obspec-utils`:
    `pip install earthaccess-auth[obstore] obspec-utils`.

    This example opens one Daymet NetCDF file for each year and reduces it
    to one number. All threads use one
    [`S3Store`][obstore.store.S3Store] with an
    [`EarthdataS3CredentialProvider`][earthaccess_auth.adapters.obstore.EarthdataS3CredentialProvider].
    The store calls the provider again when the credentials are about to
    expire, so the threads never see credentials.

    ```python
    --8<-- "examples/threads_obstore.py"
    ```

=== "boto3"

    You need only the core of `earthaccess-auth`, with no extras.

    This example downloads one Daymet file for each year. All threads use
    one [`S3CredentialManager`][earthaccess_auth.S3CredentialManager]. The
    manager is thread-safe. When many threads ask at the same time, it
    makes one request to the endpoint and all threads get the same
    credentials from its cache. It fetches new credentials 5 minutes
    before the current ones expire.

    A `boto3` session is not safe to share between threads, and a client
    keeps the credentials that it was made with. So each thread keeps its
    own client, and makes a new one only when the manager has new
    credentials.

    ```python
    --8<-- "examples/threads_boto3.py"
    ```

    If a single download can run for longer than the remaining life of
    the credentials, increase `refresh_margin` when you make the manager.

=== "xarray and dask"

    Requires `icechunk`, `xarray`, and `dask`.

    With xarray you don't usually make threads yourself. `chunks={}` makes
    each variable a dask array, and dask's default scheduler reads the
    chunks from a thread pool. This example computes a time series from
    the
    [TEMPO virtual Icechunk store on Source Cooperative](https://source.coop/pangeo/tempo-virtual-icechunk).
    The store is public, but its chunks are byte ranges of granules at
    NASA's ASDC, which need Earthdata Login. The repository holds the
    authorization, and all threads read through it.

    ```python
    --8<-- "examples/threads_icechunk.py"
    ```

    This script reads the chunks over HTTPS with a bearer token, so it
    runs anywhere. In `us-west-2` you can read them from S3 instead, which
    is faster. Keep the store's own containers and authorize them with
    [`earthdata_containers_credentials`][earthaccess_auth.adapters.icechunk.earthdata_containers_credentials]
    (requires the `icechunk` extra). Icechunk then gets new credentials
    when the current ones expire:

    ```python
    repo = icechunk.Repository.open(storage)
    repo = repo.reopen(
        authorize_virtual_chunk_access=earthdata_containers_credentials(repo)
    )
    ```

The scripts are in
[`examples/`](https://github.com/earthaccess-dev/earthaccess-auth/tree/main/examples).
Each script declares its own dependencies
([PEP 723](https://peps.python.org/pep-0723/)), so you can run it directly,
for example with `uv run examples/threads_rasterio.py`. The scripts that
read from S3 must run in `us-west-2`, because the temporary credentials
work only there.

Processes are different from threads. A manager holds locks, so you can't
pickle it and send it to a
[`ProcessPoolExecutor`][concurrent.futures.ProcessPoolExecutor] or a Dask
worker. An `EarthdataS3CredentialProvider` without a `manager` argument
can be pickled. In the other process it uses that process's
[`default_manager`][earthaccess_auth.default_manager], which logs in from
`EARTHDATA_TOKEN`, from `EARTHDATA_USERNAME` and `EARTHDATA_PASSWORD`, or
from `.netrc`.
