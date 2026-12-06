% Fast implementation of: upsampling, FIR filtering, and downsampling
%
% Using only lowpass filtering and decimation
% SIn (input matrix), each column contains samples of different channels 
% which are on Numerator'th position in the upsampled signal, which are 
% only samples != 0,
% SOut (output matrix), each column will contain the result of filtering at 
% the Denominator'th positions in upsampled signal, 
% timeZero is the resulting delay of the filtering (related to the maximum 
% of the impulse response at t=0): 
% the original impulse response is symmetric but with appended zeros for 
% easier handling, thus timeZero <= Delay, depending on the input and 
% output sampling rates
%
% Parameters impulseResponse, Numerator, Denominator and timeZero are
% calculated using CalculateFilterImpulseResponse(SampleRateOut,SampleRateIn)
%
% Author: roland.sottek@head-acoustics.de 

function SOut = CalculateUpFirDnFast(SIn,FilterCoeffs,Numerator,Denominator,timeZero)

    Delay                       = floor(size(FilterCoeffs,2)/2); % integer
    LenS                        = size(FilterCoeffs,2) - 1;

    % transpose input matrix in the case of wrong input format assuming
    % that NumChannels < NumInSamples
    if size(SIn,1) < size(SIn,2)
        SIn                     = SIn.';
    end
    
    % number of output samples
    NumOutSamples               = floor(size(SIn,1)*Numerator/Denominator);

    NumChannels                 = size(SIn,2);
    SOut                        = zeros(NumOutSamples,NumChannels);

    % delay line is filled with the first signal value and the last value 
    % is repeated both to reduce distortions due to filtering
    DelayL                      = ones(Delay,size(SIn,2));
    SIn                         = [DelayL.*SIn(1,:); SIn; DelayL.*SIn(end,:)];

    for IdxCh = 1:NumChannels
        % process channel by channel
        SInCh                   = SIn(:,IdxCh);
        FilterCoeffsCol         = 1;
        
        for IdxOut = 1:NumOutSamples
            % index of SIn in the upsampled signal
            IdxSUp              = (IdxOut-1) * Denominator + timeZero;
            % index of SIn in the original signal
            IdxS                = floor(IdxSUp / Numerator);
            % last index of SIn in the original signal
            IdxLastS            = IdxS + Delay + 1;
    
            % impulseResponse from sorted Array
            impulseResponse     = FilterCoeffs(FilterCoeffsCol,:);
            % sampled SInCh
            SInS                = SInCh(IdxLastS - LenS:IdxLastS);
    
            % filtering at the wanted sample positions
            % with flipped impulse response for faster calculation 
            % (see sortFilterCoeffs!)
            SOut(IdxOut,IdxCh)  = impulseResponse * SInS;

            FilterCoeffsCol     = FilterCoeffsCol + 1;
            if FilterCoeffsCol > Numerator
                FilterCoeffsCol = 1;
            end
        end
    end
end
