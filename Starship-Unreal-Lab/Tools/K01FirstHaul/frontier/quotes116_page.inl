        if(Page==1){
            Label(86,75,Quotes116.Title,31,Sea,405);
            Label(968,75,Quotes116.Age.IsEmpty()?FString():Quotes116.Age+TEXT("   /   首件 CR/U"),30,Sea,440,true);
            double Y=188;
            for(const auto& Row:Quotes116.Rows){
                if(Y>188)Box(54,Y-54,916,2,Rail);
                Label(54,Y,Row.Name,40,Paper,Row.Price.IsEmpty()?910:352);
                Label(968,Y,Row.Price,40,Row.Warn?Amber:Paper,536,true);
                Y+=106;
            }
        }else if(Page){
