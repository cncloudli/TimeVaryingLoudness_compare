function [InstantaneousSpecificLoudnessLeft, InstantaneousSpecificLoudnessRight] = ...
    FilteredSignal2MonauralInstantaneousSpecificLoudnessP(signal, Fs, dBMax)

% Parallel variant of the official ISO 532-3 reference function
% (TVL 2018/FilteredSignal2MonauralInstantaneousSpecificLoudness.m).
%
% The ONLY change is that the per-frame loop (which computes the
% instantaneous specific loudness of each 1-ms frame independently) is
% executed with parfor.  Every frame is a pure function of its own signal
% segment, so the numerical result is identical to the serial version
% (verified against the official code in results/verification).

addpath(genpath('functions'))

npts               = Fs / 1000 * 64;                     % points for FFT, 2048
nSegmentDuration   = 1;                                  % duration of segment in ms
nSamplesPerSegment = Fs / 1000 * nSegmentDuration;       % 32
nSegmentsInSignal  = floor( (length(signal) - npts) / Fs * 1000 / nSegmentDuration );

% Hann windows for 6 FFTs; 1st column 64 ms, 6th column 2 ms
wHann = zeros(npts,6);
for i = 1:6
    wHann(:,i) = [ zeros( (1 - 1/2^(i-1) ) / 2 * npts, 1 ); hann( npts / 2^(i-1) ); zeros( (1 - 1/2^(i-1) ) / 2 * npts, 1 ) ];
end

% indices which shall be used from the ffts, 20-80 Hz from the first...
vLimitingF = [20 80 500 1250 2540 4050 15000];
vLimitingIndices = zeros(1,7);
for i=1:7
    vLimitingIndices(i) = floor( vLimitingF(i) / (Fs/npts) ) + 1;
end

InstantaneousSpecificLoudnessLeft  = zeros(nSegmentsInSignal + 1, length(1.75:0.25:39) );
InstantaneousSpecificLoudnessRight = zeros(nSegmentsInSignal + 1, length(1.75:0.25:39) );

%% loop (parallel): window segment, apply stationary loudness model, move window by 1 ms
parfor iSegment = 0:nSegmentsInSignal

    idx = iSegment * nSamplesPerSegment + (1:npts);
    seg = signal(idx, :);

    [fLeftRelevant, LLeftRelevant, fRightRelevant, LRightRelevant] = ...
        SignalSegment2Spectrum(seg, Fs, dBMax, wHann, vLimitingIndices);

    if ( isempty( LLeftRelevant ) )
        SpecificLoudnessLeft = zeros(1,150);
    else
        ExcitationLevelsLeft = Spectrum2ExcitationPattern025(fLeftRelevant', LLeftRelevant');
        SpecificLoudnessLeft = Excitation2SpecificLoudnessBinaural025( ExcitationLevelsLeft );
    end
    if ( isempty( LRightRelevant ) )
        SpecificLoudnessRight = zeros(1,150);
    else
        ExcitationLevelsRight = Spectrum2ExcitationPattern025(fRightRelevant', LRightRelevant');
        SpecificLoudnessRight = Excitation2SpecificLoudnessBinaural025( ExcitationLevelsRight );
    end

    InstantaneousSpecificLoudnessLeft(iSegment+1,:)  = SpecificLoudnessLeft;
    InstantaneousSpecificLoudnessRight(iSegment+1,:) = SpecificLoudnessRight;
end
