function out = SoundField2Cochlea( s, filenameFilter )
    load(['transfer functions/' filenameFilter]);
    out(:,1) = conv( vecCoefficients, s(:,1) );
    if ( min( size(s) ) > 1 )
        out(:,2) = conv( vecCoefficients, s(:,2) );
    else
        out(:,2) = out(:,1);
    end
    N = length(vecCoefficients);
    if N == 2049                        % minimum-phase filters
        out = out((1):(end-2048),:);
    else
        error('Please check filter!')
    end
end
