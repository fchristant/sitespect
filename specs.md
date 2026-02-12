Create a python-based script that does mass performance testing of the following URL:

https://tst.philips.com.sg/

The above URL should be tested using 2 scenarios.

Scenario 1 is called "with Sitespect" and involves sending along these cookies:

setCookie	%ORIGIN%	notice_preferences=1:
setCookie	%ORIGIN%	notice_gdpr_prefs=0,1,2,3:
setCookie	%ORIGIN%	www_usa.philips.com_notice_newpoptime=1708529400000

Scenario 2 is called "without Sitespect" and involves sending along these cookies:

setCookie	%ORIGIN%	notice_preferences=1:
setCookie	%ORIGIN%	notice_gdpr_prefs=0,1:
setCookie	%ORIGIN%	www_usa.philips.com_notice_newpoptime=1708529400000

The only performance metric to capture is TTFB (time to first byte) of the HTML response.

Log the outcome of each performance run into a text file, one file per scenario. Per run, print the timestamp and the TTFB value.

It should be possible to pass in the amount of tests to run in a commandline parameter.

In the process of executing the test, implement measures to not be detected as a malicious bot. Examples are random pauses between tests, jitter, and having normal user agent and request headers.

As part of each test run, write the full html output of each test into a seperate folder. One file per run. Do the same for the response headers of each run.