The scripts are the same as the directory above, except we run devito for `nt` seconds
so that we can study whether there is acceleration from FNO if we interpret the `z` axis
as time (predicting only the surface wavefield). 

To do this, we take the `nz` values used in the FNO experiments and convert them to equivalent
durations `tn=nz*1/60` where 60Hz is the sample rate (nyquist at 30Hz max frequency). 