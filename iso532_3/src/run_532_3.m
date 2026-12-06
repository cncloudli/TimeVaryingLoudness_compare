function run_532_3(whichGroup)
% RUN_532_3  Batch loudness calculation for ISO 532-3 verification.
%
%   run_532_3()           % run both groups (annexB, annexC)
%   run_532_3('annexB')   % only the 25 Annex B test signals
%   run_532_3('annexC')   % only the Annex C pure-tone examples
%
% For every signal:
%   - the file is copied to  iso532_3/work/<NAME>/<NAME>.wav
%   - loudness is computed with tv2018p (official tv2018, frame loop
%     parallelised; numerically identical, see check_equivalence)
%   - results are written to  iso532_3/results/models/<NAME>/
%        result.mat   : L, ST, LT, instL, instR, meta
%        loudness.csv : time_ms, short_term_sone, short_term_phon,
%                       long_term_sone, long_term_phon
%   - a one-line summary is appended to results/models/summary_532_3.csv
%
% Re-running skips signals whose result.mat already exists (idempotent).

if nargin < 1, whichGroup = 'all'; end

here   = fileparts(mfilename('fullpath'));      % ...\iso532_3\src
root   = fileparts(here);                        % ...\iso532_3
stdDir = fullfile(root,'standards','ISO_532-3');
workDir= fullfile(root,'work');
resDir = fullfile(root,'results','models');
if ~exist(resDir,'dir'), mkdir(resDir); end

addpath(genpath(stdDir));
addpath(here);
cd(stdDir);                                      % tv2018p does addpath(genpath(pwd))

% ---- parallel pool (fall back to serial if unavailable) -----------------
usePar = true;
try
    p = gcp('nocreate');
    if isempty(p), p = parpool('local', 8); end
    fprintf('[run_532_3] parpool ready: %d workers\n', p.NumWorkers);
catch ME
    usePar = false;
    fprintf('[run_532_3] parpool unavailable (%s); running serially\n', ME.message);
end

% ---- signal table -------------------------------------------------------
S = {};
% --- Annex B (test signals are 32 kHz; dBMax = 100) ---
S{end+1} = mk('TS01','Testsignal1_1000Hz94dB.wav',            'ff_32000.mat', 100, 'annexB');
S{end+1} = mk('TS02','Testsignal2_250Hz80dB.wav',              'ff_32000.mat', 100, 'annexB');
S{end+1} = mk('TS03','Testsignal3_1kHz60dB.wav',               'ff_32000.mat', 100, 'annexB');
S{end+1} = mk('TS04','Testsignal4_4kHz40dB.wav',               'ff_32000.mat', 100, 'annexB');
S{end+1} = mk('TS05','Testsignal5_pinknoise60dB.wav',          'ff_32000.mat', 100, 'annexB');
S{end+1} = mk('TS06','Testsignal6_tone250Hz30dB-80dB.wav',     'ff_32000.mat', 100, 'annexB');
S{end+1} = mk('TS07','Testsignal7_tone1kHz30dB-80dB.wav',      'ff_32000.mat', 100, 'annexB');
S{end+1} = mk('TS08','Testsignal8_tone4kHz30dB-80dB.wav',      'ff_32000.mat', 100, 'annexB');
S{end+1} = mk('TS09','Testsignal9_pinknoise0dB-50dB.wav',      'ff_32000.mat', 100, 'annexB');
S{end+1} = mk('TS10','Testsignal10_tonepulse1kHz10ms70dB.wav', 'ff_32000.mat', 100, 'annexB');
S{end+1} = mk('TS11','Testsignal11_tonepulse1kHz50ms70dB.wav', 'ff_32000.mat', 100, 'annexB');
S{end+1} = mk('TS12','Testsignal12_tonepulse1kHz500ms70dB.wav','ff_32000.mat', 100, 'annexB');
S{end+1} = mk('TS13','Testsignal13_combinedtonepulses1kHz.wav','ff_32000.mat', 100, 'annexB');
S{end+1} = mk('TS14','Testsignal14_propellerdrivenairplane.wav','ff_32000.mat',100, 'annexB');
S{end+1} = mk('TS15','Testsignal15_vehicleinterior40kmh.wav',  'df_32000.mat', 100, 'annexB');
S{end+1} = mk('TS16','Testsignal16_hairdryer.wav',             'ff_32000.mat', 100, 'annexB');
S{end+1} = mk('TS17','Testsignal17_machinegun.wav',            'ff_32000.mat', 100, 'annexB');
S{end+1} = mk('TS18','Testsignal18_hammer.wav',                'ff_32000.mat', 100, 'annexB');
S{end+1} = mk('TS19','Testsignal19_doorcreak.wav',             'ff_32000.mat', 100, 'annexB');
S{end+1} = mk('TS20','Testsignal20_shakingcoins.wav',          'ff_32000.mat', 100, 'annexB');
S{end+1} = mk('TS21','Testsignal21_jackhammer.wav',            'ff_32000.mat', 100, 'annexB');
S{end+1} = mk('TS22','Testsignal22_ratchetwheellarge.wav',     'ff_32000.mat', 100, 'annexB');
S{end+1} = mk('TS23','Testsignal23_typewriter.wav',            'ff_32000.mat', 100, 'annexB');
S{end+1} = mk('TS24','Testsignal24_woodpecker.wav',            'ff_32000.mat', 100, 'annexB');
S{end+1} = mk('TS25','Testsignal25_fullcanrattle.wav',         'ff_32000.mat', 100, 'annexB');
% --- Annex C pure-tone examples (1 kHz / 3 kHz / 100 Hz) ---
% Annex C files use a DIFFERENT calibration from Annex B: full-scale sine =
% 94 dB SPL (Annex B: 100 dB SPL).  Measured peak of "C1_1 40 dB.wav" is
% 0.002 = 10^((40-94)/20), so dBMax must be 94 for these files.
lv = [10 20 30 40 50 60 70 80];
for k = 1:numel(lv)
    f = sprintf('C1_1 %d dB.wav', lv(k));
    S{end+1} = mk(sprintf('AC1_1_%02d',lv(k)), f, 'ff_32000.mat', 94, 'annexC');
end
for k = [20 40 60 80]
    f = sprintf('C1_2 %d dB.wav', k);
    S{end+1} = mk(sprintf('AC1_2_%02d',k), f, 'ff_32000.mat', 94, 'annexC');
end
S{end+1} = mk('AC1_4_50', 'C1_4 50 dB.wav', 'ff_32000.mat', 94, 'annexC');

% ---- run ---------------------------------------------------------------
sumFile = fullfile(resDir,'summary_532_3.csv');
if ~exist(sumFile,'file')
    fid = fopen(sumFile,'w','n','UTF-8');
    fprintf(fid,'name,group,file,filter,dBMax,duration_s,n_frames,L_max_sone,ST_max_sone,LT_max_sone,elapsed_s,status\n');
    fclose(fid);
end

nRun = 0;
for i = 1:numel(S)
    s = S{i};
    if ~strcmp(whichGroup,'all') && ~strcmp(whichGroup,s.group), continue; end
    outDir = fullfile(resDir, s.name);
    if ~exist(outDir,'dir'), mkdir(outDir); end
    if exist(fullfile(outDir,'result.mat'),'file')
        fprintf('[skip] %s (already done)\n', s.name); continue;
    end

    if strcmp(s.group,'annexB')
        srcFile = fullfile(stdDir,'code for tables','sounds Annex B', s.file);
    else
        srcFile = fullfile(stdDir,'code for tables','sounds Annex C', s.file);
    end
    if ~exist(srcFile,'file')
        fprintf('[missing] %s\n', srcFile); continue;
    end

    wdir = fullfile(workDir, s.name);
    if ~exist(wdir,'dir'), mkdir(wdir); end
    localWav = fullfile(wdir, [s.name '.wav']);
    if ~exist(localWav,'file'), copyfile(srcFile, localWav); end

    t0 = tic; status = 'ok';
    try
        if usePar
            [L, ST, LT, instL, instR] = tv2018p(localWav, s.dBMax, s.filter);
        else
            [L, ST, LT, instL, instR] = tv2018(localWav, s.dBMax, s.filter);
        end
        el = toc(t0);

        info = audioinfo(localWav);
        meta = struct('name',s.name,'file',s.file,'filter',s.filter, ...
                      'dBMax',s.dBMax,'group',s.group, ...
                      'fs',info.SampleRate,'channels',info.NumChannels, ...
                      'duration_s',info.Duration,'elapsed_s',el, ...
                      'parpool',usePar,'matlab',version);
        save(fullfile(outDir,'result.mat'), 'L','ST','LT','instL','instR','meta');

        t = (0:numel(LT)-1)'/1000;   % 1 ms
        ph = Sone2PhonTV2015(LT);
        phST = Sone2PhonTV2015(ST);
        fid = fopen(fullfile(outDir,'loudness.csv'),'w','n','UTF-8');
        fprintf(fid,'time_ms,short_term_sone,short_term_phon,long_term_sone,long_term_phon\n');
        for k = 1:numel(t)
            fprintf(fid,'%.0f,%.6f,%.4f,%.6f,%.4f\n', t(k)*1000, ST(k), phST(k), LT(k), ph(k));
        end
        fclose(fid);

        fid = fopen(sumFile,'a','n','UTF-8');
        fprintf(fid,'%s,%s,%s,%s,%d,%.4f,%d,%.6f,%.6f,%.6f,%.2f,%s\n', ...
            s.name, s.group, s.file, s.filter, s.dBMax, info.Duration, numel(LT), ...
            L, max(ST), max(LT), el, status);
        fclose(fid);
        fprintf('[done] %-10s L=%.3f sone  (%.1f s)\n', s.name, L, el);
        nRun = nRun + 1;
    catch ME
        el = toc(t0);
        fprintf('[FAIL] %s : %s\n', s.name, ME.message);
        fid = fopen(sumFile,'a','n','UTF-8');
        fprintf(fid,'%s,%s,%s,%s,%d,,,,,,%.2f,error:%s\n', ...
            s.name, s.group, s.file, s.filter, s.dBMax, el, ME.message);
        fclose(fid);
    end
end
fprintf('[run_532_3] finished, %d new run(s)\n', nRun);
end

function s = mk(name, file, filt, dBMax, group)
s = struct('name',name,'file',file,'filter',filt,'dBMax',dBMax,'group',group);
end
