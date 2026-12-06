function [Loudness, ShortTermLoudness, LongTermLoudness, InstantaneousLoudnessLeft, InstantaneousLoudnessRight] = ...
    tv2018p(filenameSound, dBMax, filenameFilter, s, Fs)

% Parallel wrapper around the official ISO 532-3 reference implementation
% (tv2018.m).  Differences from tv2018.m:
%   1) the per-frame loop is parallelised (FilteredSignal2Monaural
%      InstantaneousSpecificLoudnessP, parfor);
%   2) no figure is created and no output txt is written (the caller saves
%      whatever it needs).
% Everything else (zero padding, outer/middle-ear FIR, trimming, AGC,
% binaural inhibition, long-term loudness) is unchanged.
%
% Numerically verified against tv2018.m (see results/verification).

addpath(genpath(pwd))

if nargin < 5
    [s, Fs] = audioread( filenameSound );
end

if ( Fs ~= 32000 )
    s = ResampleTo32kHz(s,Fs);
    Fs  = 32000;
end

% insert Fs / 1000 * 64 = 2048 zeros at the beginning and end to consider
% components at all (specially at higher) frequencies at the beginning of
% the first and at the end of the last block
s = [zeros(2048,size(s,2)); s; zeros(2048,size(s,2))];
s = SoundField2Cochlea(s, filenameFilter);

[InstantaneousSpecificLoudnessLeft, InstantaneousSpecificLoudnessRight] = ...
    FilteredSignal2MonauralInstantaneousSpecificLoudnessP( s, Fs, dBMax );

% Shorten the first and last block
InstantaneousSpecificLoudnessLeft       = InstantaneousSpecificLoudnessLeft(33:end-32,:);
InstantaneousSpecificLoudnessRight      = InstantaneousSpecificLoudnessRight(33:end-32,:);
% Start with zero
InstantaneousSpecificLoudnessLeft(1,:)  = 0;
InstantaneousSpecificLoudnessRight(1,:) = 0;

ShortTermSpecificLoudnessLeft           = InstantaneousSpecificLoudness2ShortTermSpecificLoudness( InstantaneousSpecificLoudnessLeft );
ShortTermSpecificLoudnessRight          = InstantaneousSpecificLoudness2ShortTermSpecificLoudness( InstantaneousSpecificLoudnessRight );

ShortTermLoudnessLeft  = zeros( size( ShortTermSpecificLoudnessLeft, 1 ), 1 );
ShortTermLoudnessRight = zeros( size( ShortTermSpecificLoudnessRight, 1 ), 1 );

for i = 1:size( ShortTermSpecificLoudnessLeft, 1 )
    [~, ShortTermLoudnessLeft(i), ShortTermLoudnessRight(i)] = MonauralSpecificLoudness2BinauralLoudness025( ShortTermSpecificLoudnessLeft(i,:), ShortTermSpecificLoudnessRight(i,:) );
end

LongTermLoudnessLeft   = ShortTermLoudness2LongTermLoudness( ShortTermLoudnessLeft );
LongTermLoudnessRight  = ShortTermLoudness2LongTermLoudness( ShortTermLoudnessRight );

LongTermLoudness = LongTermLoudnessLeft + LongTermLoudnessRight;

Loudness = max(LongTermLoudness);

ShortTermLoudness = ShortTermLoudnessLeft + ShortTermLoudnessRight;

InstantaneousLoudnessLeft = sum(InstantaneousSpecificLoudnessLeft,2) / 4;
InstantaneousLoudnessRight = sum(InstantaneousSpecificLoudnessRight,2) / 4;
