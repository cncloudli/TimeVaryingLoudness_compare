% Resample data to new fixed rate of 32 kHz
%
% Author: roland.sottek@head-acoustics.de 

function SOut = ResampleTo32kHz(SIn,SampleRateIn)
    SampleRateOut = 32000;
    [impulseResponse,Numerator,Denominator,~, timeZero] = CalculateFilterImpulseResponse(SampleRateOut,SampleRateIn);
    [filterCoeffs] = sortFilterCoeffs(impulseResponse,Numerator,Denominator,timeZero);
    SOut = CalculateUpFirDnFast(SIn,filterCoeffs,Numerator,Denominator,timeZero);
end
