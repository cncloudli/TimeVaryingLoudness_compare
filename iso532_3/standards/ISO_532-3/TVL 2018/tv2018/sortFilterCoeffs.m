% Sort filter coefficients for fast implementation of: 
% upsampling, FIR filtering, and downsampling
%
% Parameters impulseResponse, Numerator, Denominator and timeZero are
% calculated using CalculateFilterImpulseResponse(SampleRateOut,SampleRateIn)
%
% Author: roland.sottek@head-acoustics.de 

function [filterCoeffs] = sortFilterCoeffs(impulseResponse,Numerator,Denominator,timeZero)

    Len                     = (length(impulseResponse)-1)/Numerator; 
    if (length(impulseResponse)-1)/2 == timeZero % no zeros append
        Len                 = Len + 1;
        impulseResponse     = [impulseResponse zeros(1,Numerator-1)];
    else
        if Len == round(Len)
            impulseResponse = impulseResponse(1:end-1);
        else
            Len             = round(Len);
        end
    end

    if Len ~= round(Len)
        error('Len is not an integer!')
    end

    filterCoeffs            = zeros(Numerator,Len);
    Diff                    = zeros(Numerator,1);

    for Idx = 1:Numerator
        % index of SIn in the upsampled signal
        IdxSUp              = (Idx-1) * Denominator + timeZero;
        % index of SIn in the original signal
        IdxS                = floor(IdxSUp / Numerator);
        % Difference between i'th Denominator sample and the corresponding 
        % Numerator sample (!=0) in the upsampled signal
        Diff(Idx)           = IdxSUp - IdxS * Numerator;

        % flip impulse response for faster calculation 
        % (see CalculateUpFirDnFast!)
        filterCoeffs(Idx,:) = flip(impulseResponse(Diff(Idx)+1:Numerator:end));
    end
end
