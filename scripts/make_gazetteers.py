from pathlib import Path

FIRST = """aarav aditya abhishek akash akshay amit amar anand anil ankit anup arjun arun ashok ashwin bharat bhaskar chandan chetan darshan deepak dhruv dinesh ganesh gaurav girish gopal govind harish harsh hemant hari imran irfan jagadish jayant karthik kiran krishna kunal lokesh madhav mahesh manish manoj mohan mukesh naveen nikhil nitin pavan pradeep prakash pranav prasad pratik rahul raj rajesh rajiv rakesh ramesh ravi rohan rohit sachin sagar sanjay santosh satish shankar shivakumar shreyas siddharth srinivas subramanian sudhir sunil suraj suresh tarun uday umesh varun venkatesh vijay vikas vikram vinay vinod vishal vivek yash yogesh
mohammed mohammad abdul ahmed asif faisal farhan salman shahid zahir arif aslam nadeem rizwan tariq javed mustafa ibrahim
gurpreet harpreet jaspreet manpreet balwinder jagjit amarjit
joseph thomas george mathew peter john paul anthony francis
basavaraj channabasappa manjunath nagaraj shivanand veeresh mallikarjun raghavendra sudarshan prashanth dayanand basavaraju shivaraj chandrashekar lingaraj
aishwarya ananya anitha anita anjali ankita anusha aparna archana asha bhavana chaitra deepa deepika devi divya gayatri geetha harini indira jyothi kavita kavya lakshmi latha madhuri mamatha meena meenakshi megha nandini neha nisha padma pallavi pooja prathima priya priyanka radha rashmi rekha renuka revathi rohini sangeetha sarita savitha shalini shilpa shobha shruthi shweta smitha sneha sowmya sunitha sunita supriya swati tanvi uma usha vandana vani vidya vimala yamini
fatima ayesha zainab shabana nasreen rukhsana sana simran amrita jasleen mary kamala sarojini lalitha vasundhara kalpana jayashree rajeshwari annapurna"""

SURNAMES = """gowda sharma patil kumar reddy naik shetty hegde rao iyer iyengar nair menon pillai khan pasha sheikh ansari qureshi siddiqui syed mirza singh kaur gill sandhu dhillon gupta agarwal bansal jain mittal goel mehta shah patel desai joshi kulkarni deshpande deshmukh jadhav pawar shinde kale bhosale chavan gaikwad yadav verma mishra tiwari pandey dubey shukla tripathi chaturvedi jha thakur chauhan rathore bhat bhatt kamath pai prabhu shenoy acharya murthy moorthy krishnamurthy subramaniam naidu chowdary rajan raman narayanan sundaram chatterjee banerjee mukherjee bose das dutta ghosh sen roy sarkar chakraborty bhattacharya mondal biswas borah baruah hazarika gogoi mathew thomas joseph varghese abraham fernandes pereira lobo rodrigues hiremath angadi biradar kallimani poojary salian rai bangera upadhyaya hebbar nayak gaonkar parab sawant salunkhe kadam mane gawade lal prasad chand dass"""

TERMS = """nagar|layout|cross|main road|main|road|street|lane|colony|extension|apartments|apartment|block|sector|phase|stage|village|taluk|tq|district|dist|circle|badavane|nilaya|nivas|mutt|chowk|galli|marg|pura|puram|halli|palya|pet|peth|wadi|gaon|vihar|enclave|residency|towers|tower|complex|park|bazaar|market|junction|society|floor|cross road|bypass|highway|extn|mandal|ward|town|city|hills|gardens|garden|heights|villa|villas|bhavan|mahal|chawl"""

out = Path("data/gazetteers")
out.mkdir(parents=True, exist_ok=True)
(out / "first_names.txt").write_text("# common Indian first names\n" + "\n".join(sorted(set(FIRST.split()))) + "\n", encoding="utf-8")
(out / "surnames.txt").write_text("# common Indian surnames\n" + "\n".join(sorted(set(SURNAMES.split()))) + "\n", encoding="utf-8")
(out / "address_terms.txt").write_text("# address vocabulary\n" + "\n".join(TERMS.split("|")) + "\n", encoding="utf-8")
print("gazetteers written")