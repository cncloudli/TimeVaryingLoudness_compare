function run_stimuli_532_3(filtName, levelDb, tag)
% RUN_STIMULI_532_3  Single-value loudness of the six experimental stimuli
% (ISO 532-3 reference implementation, parallelised frame loop).
%
% Input : iso532_3/stimuli/in_532_3/*.wav  (32 kHz, stereo, 24 bit,
%         full-scale sine = 100 dB SPL rms)
% Output: shared/analysis/model_single_values_532_3.csv  (base condition)
%         shared/analysis/model_single_values_532_3_<tag>.csv (sensitivity runs)
%
% Metrics
%   LTmax      maximum of the long-term loudness (standard-recommended value
%              for sounds up to 5 s, 7.9)
%   STmax      maximum of the short-term loudness
%   LTmean_e   "intensity-like" time average of the long-term loudness level
%              (7.9 NOTE): phon -> 10^(L/10) -> mean -> phon -> sone
%              (outside the standard's scope for <= 5 s sounds; reported for
%              methodological comparison only)
%
% Sensitivity runs (plan 7.4) change one thing at a time; the level offset is
% applied through dBMax (= 100 dB SPL for the base files), which shifts every
% level by exactly that amount without requantising the 24-bit input:
%
%   run_stimuli_532_3('df_32000.mat', 0, 'df_z0')
%   run_stimuli_532_3('ed_32000.mat', 0, 'ed_z0')
%   run_stimuli_532_3('ff_32000.mat', -10, 'ff_m10')
%   run_stimuli_532_3('ff_32000.mat', 10, 'ff_p10')

if nargin < 1 || isempty(filtName), filtName = 'ff_32000.mat'; end
if nargin < 2 || isempty(levelDb),  levelDb = 0; end
if nargin < 3, tag = ''; end

here = fileparts(mfilename('fullpath'));
root = fileparts(here);
proj = fileparts(root);
stdDir = fullfile(root,'standards','ISO_532-3');
inDir  = fullfile(root,'stimuli','in_532_3');
outDir = fullfile(proj,'shared','analysis');

addpath(genpath(stdDir));
addpath(here);
cd(stdDir);

if isempty(gcp('nocreate'))
    try, parpool('local', 8); catch, end
end

dBMax = 100 + levelDb;
if isempty(tag)
    suffix = '';
else
    suffix = ['_' tag];
end
outCsv = fullfile(outDir, ['model_single_values_532_3' suffix '.csv']);
keepMats = isempty(tag) && abs(levelDb) < 1e-9 && strcmp(filtName, 'ff_32000.mat');

stimuli = {'TS14_propeller','TS16_hairdryer','TS19_doorcreak', ...
           'TS20_coins','TS21_jackhammer','TS23_typewriter'};
fid = fopen(outCsv,'w','n','UTF-8');
fprintf(fid,'stimulus,model,metric,value\n');

for k = 1:numel(stimuli)
    name = stimuli{k};
    wav = fullfile(inDir,[name '.wav']);
    if ~exist(wav,'file')
        fprintf('[missing] %s\n', wav); continue;
    end
    [L, ST, LT] = tv2018p(wav, dBMax, filtName);

    phon = Sone2PhonTV2015(LT);
    I    = 10.^(phon/10);
    phonMean = 10*log10(mean(I));
    Nmean = Phon2SoneTV2018(phonMean);

    metrics = {'LTmax', L; 'STmax', max(ST); 'LTmean_e', Nmean};
    for m = 1:size(metrics,1)
        fprintf(fid,'%s,ISO532-3,%s,%.6f\n', name, metrics{m,1}, metrics{m,2});
    end
    fprintf('[ok] %-16s LTmax=%.3f  STmax=%.3f  LTmean_e=%.3f\n', name, L, max(ST), Nmean);

    % keep the time functions for later plotting (base condition only)
    if keepMats
        outMat = fullfile(outDir, sprintf('stim_%s_532_3.mat', name));
        save(outMat, 'ST', 'LT', 'phon');
    end
end
fclose(fid);
fprintf('filter=%s  dBMax=%g  written: %s\n', filtName, dBMax, outCsv);
end
