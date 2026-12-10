# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "earthaccess-auth[obstore]",
#     "obspec-utils",
#     "xarray",
#     "h5netcdf",
#     "h5py",
# ]
# ///
"""Open one NetCDF file per year in a thread pool and reduce each to a number.
Daymet has one file per year and variable. Each task fetches a file from
S3, opens it with xarray, and computes the mean annual precipitation of
Puerto Rico. The fetches run at the same time, and they take most of the
time.
The threads share one obstore store. The store holds a credential
provider, not credentials, so no thread carries AWS credentials and a
long job keeps working after the first credentials expire. Run this in
us-west-2: the temporary credentials only work there.
"""

from concurrent.futures import ThreadPoolExecutor

import xarray as xr
from obspec_utils.readers import EagerStoreReader
from obstore.store import S3Store

import earthaccess_auth
from earthaccess_auth.adapters.obstore import EarthdataS3CredentialProvider

# Log in once, in the main thread, before any worker starts.
earthaccess_auth.set_default_auth(earthaccess_auth.login())

bucket = "ornl-cumulus-prod-protected"
store = S3Store(
    bucket,
    credential_provider=EarthdataS3CredentialProvider.for_bucket(bucket),
)

years = range(1995, 2025)


def annual_precipitation(year: int) -> float:
    """Return the mean annual precipitation of Puerto Rico in mm."""
    path = f"daymet/Daymet_Daily_V4R1/data/daymet_v4_daily_pr_prcp_{year}.nc"
    reader = EagerStoreReader(store, path)
    with xr.open_dataset(reader, engine="h5netcdf") as ds:
        total = ds["prcp"].sum("time", min_count=1)
        return float(total.mean())


with ThreadPoolExecutor(max_workers=8) as pool:
    for year, mm in zip(years, pool.map(annual_precipitation, years), strict=True):
        print(year, f"{mm:.0f} mm")
