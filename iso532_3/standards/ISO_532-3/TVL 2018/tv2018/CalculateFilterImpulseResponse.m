% Calculation of impulse response of lowpass filter for resampling:  
% (Upsample, apply FIR filter, and downsample)
% to be used in CalculateUpFirDnFast(SIn,impulseResponse,Numerator,Denominator,timeZero)
%
% Author: roland.sottek@head-acoustics.de 

function [impulseResponse, Numerator, Denominator, filterOrderAdapted, timeZero] = CalculateFilterImpulseResponse(SampleRateOut, SampleRateIn)

    [Numerator, Denominator]    = rat( SampleRateOut/SampleRateIn, 1e-12 );
    downSampling                = Denominator > Numerator;

% It should become a si-like impulse response!
% Filter order is even!

    filterOrderWanted           = 32;

% The required filter order is determined, from this subsequently
% the size of the coefficient vector and at the same time the
% length of the si period.
        
    if downSampling

% Downsampling: The cut-off frequency of the si filter is equal 
% to the output sampling rate/2 times a factor smaller than one
% Its size is chosen depending on the filter quality.
% A good filter results in a higher factor.

        dTg                     = Denominator / 0.93;

        filterOrderAdapted      = ceil( filterOrderWanted * dTg / Numerator );

    else
 
% Upsampling: The cut-off frequency of the si filter is equal to the
% input sampling rate/2. Here the safety factor is not mandatory,
% especially not if the new sampling rate is significantly
% higher than the old one.

        dTg                     = Numerator;
        filterOrderAdapted      = filterOrderWanted;

    end
 
    sizeImpResp                 = filterOrderAdapted * Numerator;
    sizeImpResp                 = floor( sizeImpResp / 2.0 ) * 2 + 1;

% Longer filters allow better low-pass filtering with an
% si-like shape of the impulse response. Without the windowing
% interpolation would be ideal for high orders. This could
% be used for distortion-free upsampling. For
% downsampling, however, it is much less distorted with windowing.
% A prerequisite for good results in downsampling is
% a sufficiently high order.

% Only whole si half-waves are written. The sampling of the si function 
% is symmetrical around t=0, therefore the si sampling 
% normally does not end exactly at the zero crossing on both sides.

    dLen                        = filterOrderWanted * dTg;

% Normal case: Period of the si function does not fit exactly into the 
% sampling scheme.
% The si sampling does not start at the zero crossing and/or the filter 
% length is slightly more than a whole number of si periods.

    Length                      = floor( dLen ) + 1;

% only for even lengths adaptation of dLen takes place

    if mod( Length,2 ) == 0
        dLen                    = round( dLen / 2.0 ) * 2;
        Length                  = dLen + 1;
    end

    dX                          = -0.5 * floor( dLen ); % sampling points of si function.

    BETA_KAISER_MAX             = 8.96;  % shape factor Kaiser window -> 90 dB Dämpfung
    BETA_KAISER_MIN             = 6.75;  % shape factor Kaiser window -> 70 dB Dämpfung
    DELTA_F_MAX                 = 0.07;  % related to sampling rate

% At short filter lengths, the shape factor of the Kaiser window is reduced 
% somewhat, resulting in a larger slope at the expense of lower attenuation. 
% (Equation from Oppenheim/Schafer "Discrete Time Signal Proc.", 1999, 
% eqs. (7.92) and (7.93)).

    BetaKaiser                  = BETA_KAISER_MAX;
    DeltaF                      = Denominator * (BetaKaiser / 0.1102 + 0.7) / (2.0 * pi * 2.285 * (Length-1));
    
    if DeltaF > DELTA_F_MAX
        BetaKaiser              = (2.285 * (Length-1) * 2.0 * pi * DELTA_F_MAX - 0.7)* 0.1102 / Denominator;
    end
    
    if BetaKaiser < BETA_KAISER_MIN
        BetaKaiser              = BETA_KAISER_MIN;
    end
    
    impulseResponse             = zeros(1,sizeImpResp);
    impulseResponse(1:Length)   = si(pi / dTg * (dX:dX+Length-1)) .* KaiserWindow(Length,BetaKaiser);
    coefSum                     = sum(impulseResponse);

    timeZero                    = (Length-1) / 2;

% Scaling: Sum of all samples of the impulse response should be Numerator.
    if coefSum ~= 0.0
        impulseResponse         = impulseResponse * Numerator / coefSum;
    end
end

% Returns the si function.
function y = si(x)

    IdxSi           = (x ~= 0.0);
    y               = ones(size(x));
	y(IdxSi)        = (sin(x(IdxSi)) ./ x(IdxSi));

end

% Returns an L-point Kaiser window with shape factor beta.
function y = KaiserWindow (L, beta)

    dArg            = 2/(L-1);
    ArgSqrt         = 1.0 - (-1:dArg:1).^2;
    BesselOfBeta    = ModifiedBessel0(beta);
    y               = ModifiedBessel0(beta * sqrt(ArgSqrt)) / BesselOfBeta;

end

% Returns the zeroth-order modified Bessel function of the first kind.
function y =  ModifiedBessel0(x)

    y               = zeros(size(x));

    for i=1:length(x)
        
        x2          = x(i).^2;

        ds          = 1.0;
        dd          = 0.0;
        ss          = 1.0;
    
        while (ds >= 1e-14 * ss)
            dd      = dd+2;
            ds      = ds * x2 / (dd * dd);
            ss      = ss+ds;
        end
    
        y(i)        = ss;

    end

end
