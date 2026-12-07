function run_stimuli_532_3()
% RUN_STIMULI_532_3  Single-value loudness of the six experimental stimuli
% (ISO 532-3 reference implementation, parallelised frame loop).
%
% Input : iso532_3/stimuli/in_532_3/*.wav  (32 kHz, stereo, 24 bit,
%         full-scale sine = 100 dB SPL rms)
% Output: shared/analysis/model_single_values_532_3.csv
%
% Metrics
%   LTmax      maximum of the long-term loudness (standard-recommended value
%              for sounds up to 5 s, 7.9)
%   STmax      maximum of the short-term loudness
%   LTmean_e   "intensity-like" time average of the long-term loudness level
%              (7.9 NOTE): phon -> 10^(L/10) -> mean -> phon -> sone
%              (outside the standard's scope for <= 5 s sounds; reported for
%              methodological comparison only)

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

stimuli = {'A_TS17_machinegun_L0','A_TS17_machinegun_Lm6', ...
           'B_TS16_hairdryer_L0','B_TS16_hairdryer_Lm6', ...
           'C_TS14_propeller_L0','C_TS14_propeller_Lm6'};
fid = fopen(fullfile(outDir,'model_single_values_532_3.csv'),'w','n','UTF-8');
fprintf(fid,'stimulus,model,metric,value\n');

for k = 1:numel(stimuli)
    name = stimuli{k};
    wav = fullfile(inDir,[name '.wav']);
    if ~exist(wav,'file')
        fprintf('[missing] %s\n', wav); continue;
    end
    [L, ST, LT] = tv2018p(wav, 100, 'ff_32000.mat');

    phon = Sone2PhonTV2015(LT);
    I    = 10.^(phon/10);
    phonMean = 10*log10(mean(I));
    Nmean = Phon2SoneTV2018(phonMean);

    metrics = {'LTmax', L; 'STmax', max(ST); 'LTmean_e', Nmean};
    for m = 1:size(metrics,1)
        fprintf(fid,'%s,ISO532-3,%s,%.6f\n', name, metrics{m,1}, metrics{m,2});
    end
    fprintf('[ok] %-6s LTmax=%.3f  STmax=%.3f  LTmean_e=%.3f\n', name, L, max(ST), Nmean);

    % keep the time functions for later plotting
    outMat = fullfile(outDir, sprintf('stim_%s_532_3.mat', name));
    save(outMat, 'ST', 'LT', 'phon');
end
fclose(fid);
fprintf('written: %s\n', fullfile(outDir,'model_single_values_532_3.csv'));
end
