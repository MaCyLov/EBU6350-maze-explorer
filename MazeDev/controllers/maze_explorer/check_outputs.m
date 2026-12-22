function check_outputs(folder)
% CHECK_OUTPUTS  Check the output files of the EBU6350 maze project for format. (v2, 5 Nov 2026:
%   no longer uses dlmread, which recent MATLAB releases have removed; a header-only confidence_log.csv passes.)
%   Run it in MATLAB in your controller folder after a run:   check_outputs
%   or give the folder:                                       check_outputs('path/to/maze_explorer')
% It prints PASS or FAIL for each file with the reason. The marking program applies the
% same checks before it scores anything.
if nargin < 1, folder = pwd; end
ok = true;
fprintf('Checking %s\n', folder);

% wallmap.csv: 15 lines x 15 integers 0..15, no header
f = fullfile(folder, 'wallmap.csv');
if ~exist(f, 'file'), report('wallmap.csv', false, 'missing'); ok = false;
else
    try
        W = read_numeric(f, 0);
        if ~isequal(size(W), [15 15]), report('wallmap.csv', false, sprintf('size is %d x %d, must be 15 x 15', size(W,1), size(W,2))); ok = false;
        elseif any(W(:) < 0 | W(:) > 15 | W(:) ~= round(W(:))), report('wallmap.csv', false, 'values must be integers 0 to 15'); ok = false;
        else report('wallmap.csv', true, sprintf('%d cells marked visited', nnz(W ~= 15))); end
    catch e, report('wallmap.csv', false, ['cannot read: ' e.message]); ok = false; end
end

% pose_log.csv: N x 4 numbers, no header, time increasing
f = fullfile(folder, 'pose_log.csv');
if ~exist(f, 'file'), report('pose_log.csv', false, 'missing'); ok = false;
else
    try
        P = read_numeric(f, 0);
        if size(P, 2) ~= 4, report('pose_log.csv', false, sprintf('%d columns, must be 4 (time,x,y,heading)', size(P,2))); ok = false;
        elseif size(P, 1) < 10, report('pose_log.csv', false, 'fewer than 10 lines'); ok = false;
        elseif any(diff(P(:,1)) <= 0), report('pose_log.csv', false, 'time must increase on every line'); ok = false;
        elseif any(abs(P(:,4)) > 3.2), report('pose_log.csv', false, 'heading must be in radians (-pi to pi)'); ok = false;
        else report('pose_log.csv', true, sprintf('%d lines, %.1f s to %.1f s', size(P,1), P(1,1), P(end,1))); end
    catch e, report('pose_log.csv', false, ['cannot read (a header line is not allowed): ' e.message]); ok = false; end
end

% signs_found.csv: header number,score,row,col,side,time; one line per number
f = fullfile(folder, 'signs_found.csv');
if ~exist(f, 'file'), report('signs_found.csv', false, 'missing'); ok = false;
else
    try
        fid = fopen(f); hdr = strtrim(fgetl(fid)); rows = {};
        while true, l = fgetl(fid); if ~ischar(l), break; end, if ~isempty(strtrim(l)), rows{end+1} = strtrim(l); end, end %#ok<AGROW>
        fclose(fid);
        if ~strcmpi(hdr, 'number,score,row,col,side,time'), report('signs_found.csv', false, ['header must be number,score,row,col,side,time, found: ' hdr]); ok = false;
        else
            nums = []; bad = '';
            for i = 1:numel(rows)
                p = strsplit(rows{i}, ',');
                if numel(p) ~= 6, bad = sprintf('line %d has %d fields', i+1, numel(p)); break; end
                n = str2double(p{1}); r = str2double(p{3}); c = str2double(p{4}); s = upper(strtrim(p{5}));
                if ~(n >= 0 && n <= 11 && n == round(n)), bad = sprintf('line %d: number must be 0 to 11', i+1); break; end
                if ~(r >= 1 && r <= 15 && c >= 1 && c <= 15), bad = sprintf('line %d: row and col must be 1 to 15', i+1); break; end
                if ~any(strcmp(s, {'N','E','S','W'})), bad = sprintf('line %d: side must be N, E, S or W', i+1); break; end
                nums(end+1) = n; %#ok<AGROW>
            end
            if ~isempty(bad), report('signs_found.csv', false, bad); ok = false;
            elseif numel(unique(nums)) < numel(nums), report('signs_found.csv', false, 'the same number appears more than once; keep one line per number'); ok = false;
            else report('signs_found.csv', true, sprintf('%d signs listed', numel(nums))); end
        end
    catch e, report('signs_found.csv', false, ['cannot read: ' e.message]); ok = false; end
end

% signs/ folder with sign_<n>.png
d = fullfile(folder, 'signs');
if ~exist(d, 'dir'), report('signs/', false, 'folder missing'); ok = false;
else
    L = dir(fullfile(d, 'sign_*.png'));
    if isempty(L), report('signs/', false, 'no sign_<number>.png files'); ok = false;
    else report('signs/', true, sprintf('%d sign pictures', numel(L))); end
end

% confidence_log.csv: header time,confidence,dx,dy,dheading
f = fullfile(folder, 'confidence_log.csv');
if ~exist(f, 'file'), report('confidence_log.csv', false, 'missing'); ok = false;
else
    try
        fid = fopen(f); hdr = strtrim(fgetl(fid)); fclose(fid);
        if ~strcmpi(hdr, 'time,confidence,dx,dy,dheading'), report('confidence_log.csv', false, ['header must be time,confidence,dx,dy,dheading, found: ' hdr]); ok = false;
        else
            C = read_numeric(f, 1);
            if ~isempty(C) && size(C, 2) ~= 5, report('confidence_log.csv', false, sprintf('%d columns, must be 5', size(C,2))); ok = false;
            elseif isempty(C), report('confidence_log.csv', true, 'header only: the rule never fired in this run (allowed)');
            else report('confidence_log.csv', true, sprintf('rule fired %d times', size(C,1))); end
        end
    catch e, report('confidence_log.csv', false, ['cannot read: ' e.message]); ok = false; end
end

% exploration_times.csv
f = fullfile(folder, 'exploration_times.csv');
if ~exist(f, 'file'), report('exploration_times.csv', false, 'missing'); ok = false;
else
    try
        fid = fopen(f); hdr = strtrim(fgetl(fid)); fclose(fid);
        want = 'explore_start_s,explore_end_s,explore_duration_s,goal_reached_s,cells_visited,signs_found';
        if ~strcmpi(hdr, want), report('exploration_times.csv', false, ['header must be ' want]); ok = false;
        else
            T = read_numeric(f, 1);
            if numel(T) ~= 6, report('exploration_times.csv', false, sprintf('%d numbers on line 2, must be 6', numel(T))); ok = false;
            else report('exploration_times.csv', true, sprintf('exploration %.0f s, goal at %.0f s, %d cells, %d signs', T(3), T(4), T(5), T(6))); end
        end
    catch e, report('exploration_times.csv', false, ['cannot read: ' e.message]); ok = false; end
end

if ok, fprintf('\nALL CHECKS PASSED\n'); else, fprintf('\nSOME CHECKS FAILED, see above\n'); end
end

function report(name, pass, msg)
if pass, fprintf('  PASS  %-22s %s\n', name, msg); else, fprintf('  FAIL  %-22s %s\n', name, msg); end
end

function M = read_numeric(f, skip)
% Read a comma-separated numeric file without dlmread (removed in recent MATLAB releases).
% skip = number of header lines to ignore. A file with a header and no data lines gives [].
txt = fileread(f);
lines = regexp(txt, '\r?\n', 'split');
lines = lines(skip + 1:end);
lines = lines(~cellfun(@(l) isempty(strtrim(l)), lines));
if isempty(lines), M = []; return; end
rows = cellfun(@(l) str2double(strsplit(strtrim(l), ',')), lines, 'UniformOutput', false);
n = cellfun(@numel, rows);
if any(n ~= n(1)), error('lines have different numbers of fields (%d to %d)', min(n), max(n)); end
M = vertcat(rows{:});
if any(isnan(M(:))), error('a field is not a number'); end
end
